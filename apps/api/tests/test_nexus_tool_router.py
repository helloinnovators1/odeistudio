import pytest

from odei_api.services.nexus_tool_router import (
    NEXUS_CAPABILITIES,
    NexusToolRouter,
    NexusToolRoutingError,
    parse_capability_profile_map,
)


class Registry:
    def __init__(self, names):
        self.names = set(names)
        self.lookups = []

    def get(self, name):
        self.lookups.append(name)
        if name not in self.names:
            raise KeyError(name)
        return name


def test_capability_mapping_accepts_only_known_capabilities_and_profile_ids():
    assert parse_capability_profile_map(
        '{"workspace.inspect":"python-tests","tests.run":"python-tests"}'
    ) == {
        "workspace.inspect": "python-tests",
        "tests.run": "python-tests",
    }


@pytest.mark.parametrize("raw", [
    "[]", '{"shell.execute":"python-tests"}',
    '{"tests.run":"../untrusted"}', '{"tests.run":null}',
    '{"tests.run":"python-tests","tests.run":"node-tests"}',
])
def test_capability_mapping_rejects_unsupported_or_malformed_entries(raw):
    with pytest.raises(ValueError):
        parse_capability_profile_map(raw)


def test_router_resolves_only_deployment_owned_profile_mapping():
    registry = Registry({"python-tests"})
    router = NexusToolRouter(
        registry=registry, mappings={"tests.run": "python-tests"},
    )
    assert router.resolve("tests.run") == "python-tests"
    assert registry.lookups == ["python-tests", "python-tests"]
    with pytest.raises(NexusToolRoutingError, match="unsupported"):
        router.resolve("shell.execute")
    with pytest.raises(NexusToolRoutingError, match="not mapped"):
        router.resolve("build.run")


def test_router_rejects_mapping_to_unconfigured_profile():
    with pytest.raises(KeyError):
        NexusToolRouter(
            registry=Registry({"python-tests"}),
            mappings={"tests.run": "missing-profile"},
        )


def test_capability_catalog_is_closed_and_bounded():
    assert NEXUS_CAPABILITIES == {
        "workspace.inspect", "tests.run", "build.run", "lint.run", "repository.review",
    }
