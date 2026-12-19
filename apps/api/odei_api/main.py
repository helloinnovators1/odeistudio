"""FastAPI application entry point and dependency lifecycle."""
import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from hmac import compare_digest
from typing import Literal
from uuid import uuid4

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException, Path, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictStr
from pymongo.errors import PyMongoError
from starlette.concurrency import run_in_threadpool

from odei_api.config import get_settings, parse_cors_origins
from odei_api.model_client import ModelConfigurationError, get_openai_client
from odei_api.mongo_client import create_mongo_client
from odei_api.security.auth import (
    Principal,
    get_current_principal,
    require_organization_membership,
)
from odei_api.security.mac_rbac import resolve_mac_access
from odei_api.services.audit_store import MongoAuditEventStore
from odei_api.services.conversation_store import MongoConversationStore
from odei_api.services.demo_data_store import MongoDemoDataStore
from odei_api.services.execution_artifacts import MongoExecutionArtifactStore
from odei_api.services.execution_profiles import load_execution_profiles
from odei_api.services.execution_runs import MongoExecutionRunStore
from odei_api.services.github_app import GitHubAppInstallationClient
from odei_api.services.mac_demo_data_api import router as mac_demo_data_router
from odei_api.services.mac_deployments import MongoMacDeploymentStore
from odei_api.services.mac_environment_api import router as mac_environment_router
from odei_api.services.mac_revision_environment_store import MongoMacRevisionEnvironmentStore
from odei_api.services.mad_incidents import (
    MadIncidentConflict,
    MadIncidentNotFound,
    MadIncidentValidationError,
    MongoMadIncidentStore,
)
from odei_api.services.mad_telemetry import collect_mad_execution_metrics, evaluate_mad_alerts
from odei_api.services.mcp_gateway import McpGateway, load_mcp_servers
from odei_api.services.nexus_agent_lifecycle import (
    MongoNexusAgentLifecycleStore,
    decode_lifecycle_key,
)
from odei_api.services.nexus_attachment_store import MongoNexusAttachmentStore
from odei_api.services.nexus_attachments_api import router as nexus_attachments_router
from odei_api.services.nexus_conversations import router as nexus_conversations_router
from odei_api.services.nexus_execution import router as nexus_execution_router
from odei_api.services.nexus_inspection import router as nexus_inspection_router
from odei_api.services.nexus_patch_proposals import MongoPatchProposalStore
from odei_api.services.nexus_patch_proposals import router as nexus_patch_proposals_router
from odei_api.services.nexus_repository_bindings import router as nexus_repository_bindings_router
from odei_api.services.nexus_tasks import router as nexus_tasks_router
from odei_api.services.nexus_usage import MongoNexusUsageStore
from odei_api.services.parallel_jobs import MongoParallelJobStore
from odei_api.services.parallel_jobs_api import router as parallel_jobs_router
from odei_api.services.planning import PlanningError, create_task_plan
from odei_api.services.projects import router as projects_router
from odei_api.services.repository_index_store import MongoRepositoryIndexStore
from odei_api.services.repository_intelligence import router as repository_intelligence_router
from odei_api.services.repository_merge_approvals import MongoRepositoryMergeApprovalStore
from odei_api.services.task_store import MongoTaskStore
from odei_api.services.workspace_snapshot_retention import run_snapshot_retention
from odei_api.services.workspace_snapshot_store import MongoWorkspaceSnapshotStore

logger = logging.getLogger(__name__)
