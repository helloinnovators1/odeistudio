"""Standalone trusted NEXUS worker supervisor.

Run with: python -m odei_api.execution_worker
The worker must run on a dedicated host with a pinned OCI runtime and no browser-facing port.
"""
from __future__ import annotations

import asyncio
import logging
import os
import shutil
import subprocess
import time
import uuid
from pathlib import Path

import httpx
from pymongo.errors import PyMongoError

from odei_api.config import get_settings
from odei_api.mongo_client import create_mongo_client
from odei_api.services.audit_store import MongoAuditEventStore
from odei_api.services.execution_artifacts import MongoExecutionArtifactStore
from odei_api.services.execution_profiles import load_execution_profiles
from odei_api.services.execution_runs import (
    ExecutionRun,
    ExecutionRunStatus,
    MongoExecutionRunStore,
)
from odei_api.services.execution_sandbox import ContainerSandbox
from odei_api.services.github_app import GitHubAppInstallationClient
from odei_api.services.mad_telemetry import MongoWorkerHeartbeatStore
from odei_api.services.nexus_specialist_agents import MongoSpecialistAgentStore
from odei_api.services.nexus_step_supervisor import NexusStepSupervisor
from odei_api.services.nexus_tool_router import NexusToolRouter, parse_capability_profile_map
from odei_api.services.task_store import MongoTaskStore
from odei_api.services.workspace_changes import WorkspaceChangeError, capture_workspace_changes
from odei_api.services.workspace_snapshot_store import MongoWorkspaceSnapshotStore
from odei_api.services.workspace_snapshots import WorkspaceSnapshotIngestor

logger = logging.getLogger("odei.execution.worker")


def _create_execution_run_store(database, client, audit):
    """Build a project-fenced run store for the standalone worker."""
    return MongoExecutionRunStore(
        database["execution_runs"], database["execution_run_events"], client,
        audit_store=audit, projects=database["projects"],
        snapshots=database["workspace_snapshots"],
    )


class ExecutionWorker:
    """Lease-supervised worker that verifies immutable snapshots before sandbox execution."""

    def __init__(self, *, worker_id, runs, snapshots, artifacts, registry, sandbox, workspace_root, tasks, task_events, heartbeats=None, github_app=None, repository_bindings=None, step_supervisor=None, specialist_store=None):
        self.worker_id = worker_id
        self.runs = runs
        self.snapshots = snapshots
        self.artifacts = artifacts
        self.registry = registry
        self.sandbox = sandbox
        self.workspace_root = Path(workspace_root).resolve(strict=True)
        self.tasks = tasks
        self.task_events = task_events
        self.heartbeats = heartbeats
        self.github_app = github_app
        self.repository_bindings = repository_bindings
        self.step_supervisor = step_supervisor
        self.specialist_store = specialist_store

    async def _publish_heartbeat(self, *, status: str, active_run_id: str | None = None) -> None:
        if self.heartbeats is None:
            return
        try:
            await self.heartbeats.heartbeat(
                worker_id=self.worker_id, status=status, active_run_id=active_run_id,
            )
        except (PyMongoError, OSError, RuntimeError, ValueError, TypeError) as exc:
            logger.warning("Worker heartbeat write failed (%s)", type(exc).__name__)

    def _audit(self, run: ExecutionRun, *, action: str, outcome: str, metadata=None):
        from uuid import uuid4
        return {
            "organization_id": run.organization_id,
            "actor_issuer": "https://odei-studio.internal",
            "actor_subject": self.worker_id,
            "action": action,
            "target_type": "nexus_execution_run",
            "target_id": run.id,
            "outcome": outcome,
            "request_id": uuid4().hex,
            "metadata": metadata or {},
        }

    async def _heartbeat_specialist(self, child: dict | None) -> None:
        if child is None:
            return
        await self.specialist_store.heartbeat(
            organization_id=child["organization_id"],
            project_id=child["project_id"],
            child_agent_id=child["child_agent_id"],
            worker_id=self.worker_id,
            lease_token=child["lease_token"],
            lease_seconds=60,
        )

    async def run_once(self, *, specialist_child: dict | None = None) -> bool:
        if specialist_child is None:
            run = await self.runs.claim_next(worker_id=self.worker_id, lease_seconds=45)
        else:
            if self.specialist_store is None:
                raise RuntimeError("Specialist execution storage is not configured")
            run = await self.runs.claim_specialist_run(
                child=specialist_child, worker_id=self.worker_id, lease_seconds=45,
            )
            if run is None:
                current = await self.runs.get(
                    organization_id=specialist_child["organization_id"],
                    run_id=specialist_child["execution_run_id"],
                )
                if current is None:
                    await self.specialist_store.finish(
                        organization_id=specialist_child["organization_id"],
                        project_id=specialist_child["project_id"],
                        child_agent_id=specialist_child["child_agent_id"],
                        worker_id=self.worker_id, lease_token=specialist_child["lease_token"],
                        expected_version=specialist_child["version"], outcome="failed",
                        result={
                            "execution_run_id": specialist_child["execution_run_id"],
                            "execution_status": "missing",
                            "recovered_after_worker_restart": True,
                        },
                    )
                elif current.status in {
                    ExecutionRunStatus.COMPLETED, ExecutionRunStatus.FAILED,
                    ExecutionRunStatus.CANCELLED, ExecutionRunStatus.EXPIRED,
                }:
                    child_outcome = (
                        "failed" if current.status is ExecutionRunStatus.EXPIRED
                        else current.status.value
                    )
                    await self.specialist_store.finish(
                        organization_id=specialist_child["organization_id"],
                        project_id=specialist_child["project_id"],
                        child_agent_id=specialist_child["child_agent_id"],
                        worker_id=self.worker_id, lease_token=specialist_child["lease_token"],
                        expected_version=specialist_child["version"],
                        outcome=child_outcome,
                        result={
                            "execution_run_id": current.id,
                            "execution_status": current.status.value,
                            "recovered_after_worker_restart": True,
                        },
                    )
                return True
        lease_token = run.lease_token
        if not lease_token:
            logger.error("Claimed execution run has no lease token")
            return True
        workspace = None
        sandbox_task: asyncio.Task | None = None
        await self._publish_heartbeat(status="busy", active_run_id=run.id)
        try:
            await self._heartbeat_specialist(specialist_child)
            if specialist_child is not None:
                router = getattr(self.step_supervisor, "tool_router", None)
                if (
                    specialist_child.get("role") != "test_engineer"
                    or "execution.run" not in specialist_child.get("capabilities", [])
                    or router is None
                ):
                    raise RuntimeError("Specialist execution capability or approved profile router is unavailable")
                approved_profiles = set()
                for capability in ("tests.run", "build.run", "lint.run"):
                    try:
                        approved_profiles.add(router.resolve(capability))
                    except ValueError:
                        continue
                if run.profile_id not in approved_profiles:
                    raise RuntimeError("Specialist execution run is outside the approved test/build/lint profile set")
            profile = self.registry.get(run.profile_id)
            if not run.snapshot_id:
                raise RuntimeError("Execution run has no immutable snapshot reference")
            stored = await self.snapshots.get_archive_for_worker(snapshot_id=run.snapshot_id)
            if stored is None:
                raise RuntimeError("Workspace snapshot is missing or expired")
            metadata, archive = stored
            if (
                metadata.get("organization_id") != run.organization_id
                or metadata.get("project_id") != run.project_id
                or metadata.get("task_id") != run.task_id
                or metadata.get("sha256") != run.snapshot_sha256
            ):
                raise RuntimeError("Workspace snapshot tenant binding or digest metadata mismatch")
            record = WorkspaceSnapshotIngestor(self.workspace_root).ingest(archive)
            workspace = record.path
            if record.sha256 != run.snapshot_sha256:
                raise RuntimeError("Workspace snapshot content digest verification failed")
            await self._heartbeat_specialist(specialist_child)
            await self.runs.mark_running(
                organization_id=run.organization_id, run_id=run.id,
                worker_id=self.worker_id, lease_token=lease_token,
            )
            await self._heartbeat_specialist(specialist_child)
            sandbox_task = asyncio.create_task(
                self.sandbox.run(profile, workspace, arguments=run.arguments)
            )
            while not sandbox_task.done():
                done, _ = await asyncio.wait({sandbox_task}, timeout=5)
                if done:
                    break
                await self.runs.heartbeat(
                    organization_id=run.organization_id, run_id=run.id,
                    worker_id=self.worker_id, lease_token=lease_token, lease_seconds=45,
                )
                await self._publish_heartbeat(status="busy", active_run_id=run.id)
                await self._heartbeat_specialist(specialist_child)
                current = await self.runs.get(organization_id=run.organization_id, run_id=run.id)
                if current is None:
                    raise RuntimeError("Execution run disappeared while worker held its lease")
                if current.cancel_requested:
                    sandbox_task.cancel()
                    try:
                        await sandbox_task
                    except asyncio.CancelledError:
                        pass
                    await self.runs.finish(
                        organization_id=run.organization_id, run_id=run.id,
                        worker_id=self.worker_id, lease_token=lease_token,
                        outcome=ExecutionRunStatus.CANCELLED,
                        audit_event=self._audit(run, action="nexus.execution.cancelled",
                                                outcome="success", metadata={"phase": "sandbox"}),
                        tasks=self.tasks, task_events=self.task_events,
                    )
                    if specialist_child is not None:
                        await self.specialist_store.finish(
                            organization_id=specialist_child["organization_id"],
                            project_id=specialist_child["project_id"],
                            child_agent_id=specialist_child["child_agent_id"],
                            worker_id=self.worker_id, lease_token=specialist_child["lease_token"],
                            expected_version=specialist_child["version"], outcome="cancelled",
                            result={"execution_run_id": run.id, "execution_status": "cancelled"},
                        )
                    return True
            result = await sandbox_task
            await self._heartbeat_specialist(specialist_child)
            await self.runs.mark_collecting(
                organization_id=run.organization_id, run_id=run.id,
                worker_id=self.worker_id, lease_token=lease_token,
            )
            try:
                workspace_changes = capture_workspace_changes(archive, workspace)
                workspace_changes["snapshot_sha256"] = run.snapshot_sha256
            except (WorkspaceChangeError, OSError):
                # Preserve an explicit non-reviewable result rather than silently
                # dropping worker changes or storing unsafe source content.
                workspace_changes = {
                    "status": "unavailable",
                    "reason_code": "unsafe_or_unrepresentable",
                    "changed_file_count": None,
                    "content_bytes": None,
                    "snapshot_sha256": run.snapshot_sha256,
                }
            await self.artifacts.put(
                organization_id=run.organization_id, project_id=run.project_id,
                task_id=run.task_id, run_id=run.id, exit_code=result.exit_code,
                duration_ms=result.duration_ms, timed_out=result.timed_out,
                stdout=result.stdout, stderr=result.stderr,
                stdout_truncated=result.stdout_truncated,
                stderr_truncated=result.stderr_truncated,
                workspace_changes=workspace_changes,
            )
            current = await self.runs.get(organization_id=run.organization_id, run_id=run.id)
            outcome = (
                ExecutionRunStatus.CANCELLED if current and current.cancel_requested
                else ExecutionRunStatus.COMPLETED
                if result.exit_code == 0 and not result.timed_out
                else ExecutionRunStatus.FAILED
            )
            if outcome is ExecutionRunStatus.COMPLETED and run.repository_binding_version is not None:
                if self.github_app is None or self.repository_bindings is None:
                    raise RuntimeError("Trusted repository worker integration is not configured")
                binding = await self.repository_bindings.find_one({
                    "_id": f"{run.organization_id}:{run.project_id}",
                    "organization_id": run.organization_id,
                    "project_id": run.project_id,
                    "state": "verified",
                    "binding_version": run.repository_binding_version,
                })
                if binding is None:
                    raise RuntimeError("Trusted repository binding changed during execution")
                await self.runs.heartbeat(
                    organization_id=run.organization_id, run_id=run.id,
                    worker_id=self.worker_id, lease_token=lease_token, lease_seconds=300,
                )
                await self._heartbeat_specialist(specialist_child)
                provenance = await self.github_app.create_workspace_pull_request(
                    binding=binding, workspace=workspace, run_id=run.id,
                    base_sha=run.repository_base_sha,
                )
                if provenance is not None:
                    await self.runs.heartbeat(
                        organization_id=run.organization_id, run_id=run.id,
                        worker_id=self.worker_id, lease_token=lease_token, lease_seconds=300,
                    )
                    await self._heartbeat_specialist(specialist_child)
                    await self.runs.record_worker_provenance(
                        organization_id=run.organization_id, run_id=run.id,
                        worker_id=self.worker_id, lease_token=lease_token,
                        provenance=provenance,
                        audit_event=self._audit(
                            run, action="nexus.execution.repository_provenance",
                            outcome="success",
                            metadata={
                                "repository_id": provenance["repository_id"],
                                "commit_sha": provenance["commit_sha"],
                                "tree_sha": provenance["tree_sha"],
                                "pull_request_number": provenance["pull_request_number"],
                            },
                        ),
                    )
            await self._heartbeat_specialist(specialist_child)
            await self.runs.finish(
                organization_id=run.organization_id, run_id=run.id,
                worker_id=self.worker_id, lease_token=lease_token, outcome=outcome,
                audit_event=self._audit(
                    run,
                    action="nexus.execution.complete" if outcome is ExecutionRunStatus.COMPLETED
                    else "nexus.execution.cancelled" if outcome is ExecutionRunStatus.CANCELLED
                    else "nexus.execution.failed",
                    outcome="success" if outcome is ExecutionRunStatus.COMPLETED else "failure",
                    metadata={"exit_code": result.exit_code, "timed_out": result.timed_out,
                              "duration_ms": result.duration_ms},
                ),
                tasks=self.tasks, task_events=self.task_events,
            )
            if specialist_child is not None:
                await self.specialist_store.finish(
                    organization_id=specialist_child["organization_id"],
                    project_id=specialist_child["project_id"],
                    child_agent_id=specialist_child["child_agent_id"],
                    worker_id=self.worker_id, lease_token=specialist_child["lease_token"],
                    expected_version=specialist_child["version"],
                    outcome=outcome.value,
                    result={
                        "execution_run_id": run.id, "execution_status": outcome.value,
                        "exit_code": result.exit_code, "timed_out": result.timed_out,
                        "duration_ms": result.duration_ms,
                    },
                )
            return True
        except asyncio.CancelledError:
            if sandbox_task is not None and not sandbox_task.done():
                sandbox_task.cancel()
                try:
                    await sandbox_task
                except asyncio.CancelledError:
                    pass
            raise
        except (PyMongoError, OSError, RuntimeError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as exc:
            # Lease, heartbeat, artifact or audit failure invalidates execution authority.
            # Stop the sandbox before releasing its workspace so it cannot outlive its lease.
            if sandbox_task is not None and not sandbox_task.done():
                sandbox_task.cancel()
                try:
                    await sandbox_task
                except asyncio.CancelledError:
                    pass
                except Exception as sandbox_error:  # noqa: BLE001 - redact sandbox details
                    logger.warning("Sandbox cancellation cleanup failed for run %s (%s)",
                                   run.id, type(sandbox_error).__name__)
            logger.warning("Execution run %s failed (%s)", run.id, type(exc).__name__)
            try:
                current = await self.runs.get(organization_id=run.organization_id, run_id=run.id)
                child_cancelled = False
                if specialist_child is not None:
                    child_current = await self.specialist_store.get(
                        organization_id=specialist_child["organization_id"],
                        project_id=specialist_child["project_id"],
                        child_agent_id=specialist_child["child_agent_id"],
                    )
                    child_cancelled = child_current is None or child_current.get("status") == "cancelled"
                if current is not None and current.worker_id == self.worker_id:
                    outcome = (
                        ExecutionRunStatus.CANCELLED
                        if current.cancel_requested or child_cancelled
                        else ExecutionRunStatus.FAILED
                    )
                    await self.runs.finish(
                        organization_id=run.organization_id, run_id=run.id,
                        worker_id=self.worker_id, lease_token=lease_token, outcome=outcome,
                        audit_event=self._audit(
                            run,
                            action="nexus.execution.cancelled"
                            if outcome is ExecutionRunStatus.CANCELLED else "nexus.execution.failed",
                            outcome="success" if outcome is ExecutionRunStatus.CANCELLED else "failure",
                            metadata={"error_type": type(exc).__name__},
                        ),
                        tasks=self.tasks, task_events=self.task_events,
                    )
                if specialist_child is not None and not child_cancelled:
                    await self.specialist_store.finish(
                        organization_id=specialist_child["organization_id"],
                        project_id=specialist_child["project_id"],
                        child_agent_id=specialist_child["child_agent_id"],
                        worker_id=self.worker_id, lease_token=specialist_child["lease_token"],
                        expected_version=specialist_child["version"],
                        outcome="cancelled" if current and current.cancel_requested else "failed",
                        result={
                            "execution_run_id": run.id,
                            "execution_status": "cancelled" if current and current.cancel_requested else "failed",
                            "error_type": type(exc).__name__,
                        },
                    )
            except (PyMongoError, OSError, RuntimeError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as finish_error:
                logger.warning("Could not finalize execution run %s (%s)", run.id, type(finish_error).__name__)
            return True
        finally:
            if workspace is not None:
                shutil.rmtree(workspace, ignore_errors=True)
            await self._publish_heartbeat(status="idle")

    async def serve(self, *, idle_seconds: float = 1.0) -> None:
        last_cleanup = 0.0
        last_heartbeat = 0.0
        try:
            await self._publish_heartbeat(status="idle")
            while True:
                now = time.monotonic()
                if now - last_heartbeat >= 15:
                    await self._publish_heartbeat(status="idle")
                    last_heartbeat = now
                await self.runs.expire_exhausted(actor_id=self.worker_id, limit=50,
                                                 tasks=self.tasks, task_events=self.task_events)
                if self.step_supervisor is not None:
                    try:
                        await self.step_supervisor.reconcile_once(limit=25)
                    except Exception as exc:  # noqa: BLE001 - isolate reconciler faults without killing the worker loop
                        # A malformed task or unexpected verifier/adapter failure must
                        # not take the entire execution fleet offline. The durable task
                        # remains recoverable on the next pass; log the exception class
                        # without leaking task content, prompts, paths or secrets.
                        logger.error(
                            "NEXUS step reconciliation pass failed (%s)",
                            type(exc).__name__,
                        )
                if now - last_cleanup >= 60:
                    await self.snapshots.delete_expired(limit=50)
                    await self.artifacts.delete_expired(limit=50)
                    last_cleanup = now
                specialist_child = None
                if self.specialist_store is not None:
                    try:
                        specialist_child = await self.specialist_store.claim_next(
                            worker_id=self.worker_id, lease_seconds=60,
                        )
                    except (PyMongoError, OSError, RuntimeError, ValueError, TypeError) as exc:
                        # A stale specialist, project write fence or transient store
                        # failure must not terminate the entire shared execution worker.
                        logger.warning(
                            "Specialist claim pass failed (%s)", type(exc).__name__,
                        )
                worked = (
                    await self.run_once(specialist_child=specialist_child)
                    if specialist_child is not None else await self.run_once()
                )
                if not worked:
                    await asyncio.sleep(idle_seconds)
        finally:
            if self.heartbeats is not None:
                try:
                    await self.heartbeats.mark_stopped(worker_id=self.worker_id)
                except (PyMongoError, OSError, RuntimeError, ValueError, TypeError) as exc:
                    logger.warning("Worker shutdown heartbeat failed (%s)", type(exc).__name__)


async def _main() -> None:
    settings = get_settings()
    if not settings.execution_runtime_path or not settings.execution_workspace_root:
        raise RuntimeError("EXECUTION_RUNTIME_PATH and EXECUTION_WORKSPACE_ROOT are required")
    registry = load_execution_profiles(settings)
    if registry is None:
        raise RuntimeError("EXECUTION_PROFILES_JSON must configure at least one approved profile")
    workspace_root = Path(settings.execution_workspace_root)
    if workspace_root.is_symlink():
        raise RuntimeError("Execution workspace root must not be a symlink")
    workspace_root.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(workspace_root, 0o700)
    client, database_name = create_mongo_client(settings)
    database = client[database_name]
    github_http = httpx.AsyncClient(timeout=10.0)
    github_app = GitHubAppInstallationClient(
        app_id=settings.github_app_id,
        private_key_b64=settings.github_app_private_key_b64,
        http_client=github_http,
    )
    audit = MongoAuditEventStore(database["audit_events"])
    await audit.initialize()
    runs = _create_execution_run_store(database, client, audit)
    await runs.initialize()
    snapshots = MongoWorkspaceSnapshotStore(database)
    await snapshots.initialize()
    artifacts = MongoExecutionArtifactStore(database)
    await artifacts.initialize()
    heartbeats = MongoWorkerHeartbeatStore(database["execution_worker_heartbeats"])
    await heartbeats.initialize()
    sandbox = ContainerSandbox(
        runtime_path=settings.execution_runtime_path,
        workspace_root=workspace_root,
    )
    task_store = MongoTaskStore(
        database["tasks"], database["task_events"], client,
        audit_store=audit, projects=database["projects"],
    )
    await task_store.initialize()
    worker_id = settings.execution_worker_id or ("worker-" + uuid.uuid4().hex)
    tool_router = NexusToolRouter(
        registry=registry,
        mappings=parse_capability_profile_map(settings.nexus_capability_profiles_json),
    )
    step_supervisor = NexusStepSupervisor(
        tasks=database["tasks"], task_store=task_store, runs=runs,
        artifacts=artifacts, worker_id=worker_id, snapshots=snapshots,
        registry=registry, tool_router=tool_router, task_events=database["task_events"],
    )
    specialist_store = MongoSpecialistAgentStore(
        database["nexus_specialist_agents"], database["nexus_specialist_agent_events"],
        client, database["projects"], database["tasks"], audit,
        database["execution_runs"], database["execution_run_events"],
    )
    await specialist_store.initialize()
    worker = ExecutionWorker(
        worker_id=worker_id, runs=runs, snapshots=snapshots, artifacts=artifacts,
        registry=registry, sandbox=sandbox, workspace_root=workspace_root,
        tasks=database["tasks"], task_events=database["task_events"],
        heartbeats=heartbeats, github_app=github_app,
        repository_bindings=database["nexus_repository_bindings"],
        step_supervisor=step_supervisor, specialist_store=specialist_store,
    )
    try:
        await worker.serve()
    finally:
        await github_http.aclose()
        await client.close()


def main() -> None:
    logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
    asyncio.run(_main())


if __name__ == "__main__":
    main()
