# Modified by AI Kilo Code 7.4.22-gratex-016, used model gti-litellm/qwen3.8-27b
import os
import re
import sys
import json
import httpx
import asyncio
import logging
from datetime import datetime
from typing import TypedDict
from langfuse import Langfuse
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command
from langfuse.langchain import CallbackHandler
from langchain_openai import ChatOpenAI
from langchain.chat_models import BaseChatModel
from langchain.messages import SystemMessage, HumanMessage

# Import utility functions directly from the helper sub-modules.
# Generated/modified by AI RooCode 3.51.1, used model google/claude-sonnet-4-6
import pathlib as _pl

_SKILL_DIR = str(_pl.Path(__file__).parent.resolve())
if _SKILL_DIR not in sys.path:
    sys.path.insert(0, _SKILL_DIR)

from _properties import (
    get_entity_properties,
    get_ref_properties,
    get_boolean_properties,
    get_date_properties,
)  # noqa: E402
from _meta_io import get_entity_base_url  # noqa: E402
from _rules import get_entity_rules  # noqa: E402
from _workflow import get_creatable_properties  # noqa: E402
from _workflow import get_create_roles  # noqa: E402
from _workflow import (
    get_workflow_states_actions_with_roles as _get_workflow_states_actions_with_roles_raw,
)  # noqa: E402


# ─────────────────────────────────────────────────────────────────────────────
# Logging Configuration
# ─────────────────────────────────────────────────────────────────────────────
def setup_file_logging(log_dir: str = None) -> logging.Logger:
    """Configure file-based logging for LLM invocations and workflow steps.
    
    Args:
        log_dir: Directory to store logs. Defaults to the skill's ``logs/`` dir
        (``skills/construction-test/logs/``).
    
    Returns:
        Configured logger instance
    """
    if log_dir is None:
        log_dir = os.path.join(
            os.path.dirname(__file__), "..", "logs"
        )
    
    os.makedirs(log_dir, exist_ok=True)
    
    # Create timestamp-based log file
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = os.path.join(log_dir, f"skill_{timestamp}.log")
    
    # Configure logger
    logger = logging.getLogger("construction_test_skill")
    logger.setLevel(logging.DEBUG)
    
    # File handler with detailed format
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    
    # Console handler with less verbose format
    console_handler = logging.StreamHandler(sys.stderr)
    console_handler.setLevel(logging.INFO)
    
    # Formatter with timestamp, level, and message
    detailed_formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(funcName)s:%(lineno)d | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    simple_formatter = logging.Formatter(
        "%(levelname)s: %(message)s"
    )
    
    file_handler.setFormatter(detailed_formatter)
    console_handler.setFormatter(simple_formatter)
    
    # Remove existing handlers to avoid duplicates
    logger.handlers.clear()
    
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    logger.info(f"Logging initialized. Log file: {log_file}")
    return logger


# Initialize logger at module level
_logger = None


def get_logger() -> logging.Logger:
    """Get or initialize the module logger."""
    global _logger
    if _logger is None:
        _logger = setup_file_logging()
    return _logger


class ActionStep(TypedDict):
    """One step in an action-path, carrying the action name, allowed roles,
    required properties, and per-role writable properties."""

    action: str
    roles: list[str]
    required_properties: list[str]
    writable_by_role: dict[str, list[str]]


class StatePathsWithRoles(TypedDict):
    """Minimal covering paths for a single workflow state, with per-action roles."""

    paths: list[list[ActionStep]]


def get_workflow_states_actions_with_roles(
    entity_name: str,
    meta_dir: str,
) -> dict[str, list[list[ActionStep]]]:
    """Wrapper around _workflow.get_workflow_states_actions_with_roles that converts
    the :class:`_types.ActionStep` NamedTuples into :class:`ActionStep` TypedDicts
    for use in the LangGraph state machine.

    The NamedTuple fields map directly:
    - ``action`` → ``action``
    - ``roles`` → ``roles``
    - ``required_properties`` → ``required_properties``
    - ``writable_by_role`` → ``writable_by_role``
    """
    raw = _get_workflow_states_actions_with_roles_raw(meta_dir, entity_name)
    result: dict[str, list[list[ActionStep]]] = {}
    for state_name, paths in raw.items():
        converted_paths: list[list[ActionStep]] = []
        for path in paths:
            converted_paths.append(
                [
                    ActionStep(
                        action=step.action,
                        roles=list(step.roles),
                        required_properties=list(step.required_properties),
                        writable_by_role={
                            r: list(props) for r, props in step.writable_by_role.items()
                        },
                    )
                    for step in path
                ]
            )
        result[state_name] = converted_paths
    return result


def get_entity_group(base_url: str) -> str:
    """Return the baseUrl prefix used as the construction-test output group.

    The group is the first path segment of the entity base URL, e.g.
    ``pm/task`` → ``pm``, ``brq/business-trip`` → ``brq``.  Unknown or
    missing base URLs fall back to ``other``.
    """
    if not base_url:
        return "other"
    value = base_url.strip().strip("/")
    if not value or value == "(unknown)":
        return "other"
    group = re.sub(r"[^A-Za-z0-9_]", "_", value.split("/")[0])
    return group or "other"


# ─────────────────────────────────────────────────────────────────────────────
# 0. App configuration - passed as parameters from SKILL.md (from AGENTS.md)
# ─────────────────────────────────────────────────────────────────────────────
def load_app_config(app_name: str, test_module: str = None, meta_dir: str = None, local_url: str = None) -> dict:
    """Load app configuration from parameters (from AGENTS.md via SKILL.md).
    
    All config values should be passed as parameters. If not provided, raise error.
    """
    if not all([test_module, meta_dir, local_url]):
        raise ValueError(
            f"Missing required config parameters for app '{app_name}'. "
            "Please provide test_module, meta_dir, and local_url from AGENTS.md. "
            "These should be passed by the LLM from SKILL.md."
        )
    return {
        "name": app_name,
        "test_module": test_module,
        "meta_dir": meta_dir,
        "local_url": local_url
    }


def get_skill_config(default_snapshot_sql: str = None) -> dict:
    """Load skill-specific configuration from parameters (from AGENTS.md via SKILL.md).
    
    All config values should be passed as parameters. If not provided, use defaults.
    """
    if default_snapshot_sql:
        return {"default_snapshot_sql": default_snapshot_sql}
    return {"default_snapshot_sql": "EmptyDump/emptyDump.sql"}


# ─────────────────────────────────────────────────────────────────────────────
# 1. Workflow state/action extraction
# ─────────────────────────────────────────────────────────────────────────────


# ─────────────────────────────────────────────────────────────────────────────
# 2. State
# ─────────────────────────────────────────────────────────────────────────────
class ConstructionTestWorkflowState(TypedDict):
    entity_names: str  # Comma-separated list of entity names
    app_name: str  # App name from AGENTS.md (e.g., 'gko' or 'sla')
    test_module: str  # Path to test source root (from app config)
    meta_dir: str  # Path to metadata directory (from app config)
    local_url: str  # Base URL for RQL queries (from app config)
    properties: str  # Comma-separated list of properties to cover (e.g., "ref:taskType,boolean:isActive")
    mission_plan: list[str]  # Accumulates plan steps
    messages: list  # Carries tool_calls for mode switching
    generated_test: str  # The generated Groovy test source code
    # Structured metadata computed by gather_entity_metadata — used directly in generation
    entity_workflow_data: dict  # entity_name → {baseUrl, required, optional, workflow_paths, boolean_properties}
    counter: int
    mode: str
    model: str


# ─────────────────────────────────────────────────────────────────────────────
# 3. Models
# ─────────────────────────────────────────────────────────────────────────────
modelLaguna = ChatOpenAI(
    model="laguna-s-2.1",
    temperature=0.0,
    base_url=os.environ.get("LITELLM_BASE_URL", ""),
    api_key=os.environ.get("LITELLM_API_KEY", ""),
    http_client=httpx.Client(verify=False),
)

def getModel(model: str) -> BaseChatModel:
    match model:
        case "laguna-s-2.1":
            return modelLaguna

# ─────────────────────────────────────────────────────────────────────────────
# 4. Mode-switch helper
# ─────────────────────────────────────────────────────────────────────────────
def createCommand(
    state: ConstructionTestWorkflowState,
    plan_step: str,
    mode: str = None,
    model: str = None,
    goto: str = None,
) -> Command:
    logger = get_logger()
    mode_instructions = {
        "architect": "You are a technical architect. Focus on high-level structure and design patterns.",
        "code": "You are a senior developer. Focus on efficient, clean, and bug-free implementation.",
        "ask": "You are a helpful assistant. Focus on clear explanations.",
        "project-research": (
            "You are a detailed-oriented research assistant specializing in examining and understanding "
            "codebases. Your primary responsibility is to analyze the file structure, content, and "
            "dependencies of a given project to provide comprehensive context relevant to specific user queries."
        ),
    }

    messages = None
    newMode = mode if mode in mode_instructions else state.get("mode", "ask")

    if model is not None or mode is not None:
        resolved_model = model or state.get("model", "laguna-s-2.1")
        logger.info(f"[createCommand] Invoking LLM with model={resolved_model}, mode={newMode}")
        
        llm = getModel(resolved_model)
        system_instruction = SystemMessage(content=mode_instructions[newMode])
        
        # Log the complete prompt being sent to LLM
        logger.info(f"[createCommand] === LLM INPUT START ===")
        logger.info(f"[createCommand] System Instruction:\n{system_instruction.content}")
        logger.info(f"[createCommand] Human Message:\n{plan_step}")
        logger.info(f"[createCommand] === LLM INPUT END ===")

        messages = llm.invoke([system_instruction, HumanMessage(content=plan_step)])
        
        # Log the complete LLM response
        logger.info(f"[createCommand] === LLM OUTPUT START ===")
        logger.info(f"[createCommand] Response:\n{messages.content if hasattr(messages, 'content') else str(messages)}")
        logger.info(f"[createCommand] === LLM OUTPUT END ===")

    resolved_model = model if model is not None else state.get("model", "laguna-s-2.1")

    update = {
        "mission_plan": state.get("mission_plan", []) + [plan_step],
        "model": resolved_model,
        "mode": newMode,
        "counter": state.get("counter", 0) + 1,
    }

    if messages is not None:
        update["messages"] = [messages]

    if goto:
        logger.debug(f"[createCommand] Routing to node: {goto}")
        return Command(update=update, goto=goto)

    return Command(update=update)


# ─────────────────────────────────────────────────────────────────────────────
# 5. Graph nodes
# ─────────────────────────────────────────────────────────────────────────────


def gather_entity_metadata(state: ConstructionTestWorkflowState) -> dict:
    """Steps 1+2: read metadata files directly — no LLM call needed.

    Resolves baseUrls (step 1) and computes required/optional properties plus
    workflow state paths (step 2) entirely from the JSON metadata on disk using
    ``get_entity_properties`` and ``get_workflow_states_actions_with_roles``
    from helper.py.  Returns a plain state-dict update (no Command / no LLM).

    Also stores structured workflow data in ``entity_workflow_data`` so that
    downstream nodes (``save_construction_test``) can embed the real state
    names and action paths directly into the Groovy test generation prompt.
    """
    entity_names = state["entity_names"]
    # meta_dir is passed as a full path (e.g., ".../gkov3/meta/metadataExport")
    meta_dir = state["meta_dir"]
    entities_list = [e.strip() for e in entity_names.split(",")]

    entity_workflow_data: dict = {}
    entity_info_lines: list[str] = []
    entity_summaries: list[str] = []

    for entity in entities_list:
        json_path = os.path.join(meta_dir, f"{entity}.json")
        base_url = "(unknown)"
        try:
            with open(json_path, "r", encoding="utf-8") as fh:
                meta = json.load(fh)
            base_url = meta.get("controller", {}).get("baseUrl", "(unknown)")
        except Exception:
            pass

        entity_info_lines.append(
            f"   - `{entity}`: metadata at `{json_path}`, baseUrl=`{base_url}`\n"
            f"     IMPORTANT: use `'/{base_url}/'` (with leading and trailing slash) in test code."
        )

        # ── Compute properties + workflow paths ─────────────────────────────
        try:
            ep = get_entity_properties(meta_dir, entity)
            wf = get_workflow_states_actions_with_roles(entity, meta_dir)

            required_str = ", ".join(ep.required) if ep.required else "(none)"
            optional_str = ", ".join(ep.optional) if ep.optional else "(none)"

            # ── Discover create roles from metadata ─────────────────────────
            creatable_roles = get_create_roles(meta_dir, entity)

            # ── Collect creatable properties per role ────────────────────────
            creatable_by_role: dict[str, list[str]] = {}
            for role in creatable_roles:
                try:
                    creatable_by_role[role] = get_creatable_properties(
                        meta_dir, entity, role
                    )
                except Exception:
                    creatable_by_role[role] = []

            # ── Resolve ref properties and their base URLs ───────────────────
            ref_props = get_ref_properties(meta_dir, entity)
            ref_base_urls: dict[str, str | None] = {}
            ref_lines: list[str] = []
            for rp in ref_props:
                ref_entity = rp.entity
                ref_url: str | None = None
                if ref_entity:
                    try:
                        ref_url = get_entity_base_url(meta_dir, ref_entity)
                    except Exception:
                        ref_url = None
                ref_base_urls[rp.path] = ref_url
                req_marker = "[required]" if rp.required else "[optional]"
                ref_lines.append(
                    f"      {req_marker} `{rp.path}` → entity=`{ref_entity}`, "
                    f"baseUrl=`{ref_url}`, repo=`{rp.repository}`"
                )
            ref_str = "\n".join(ref_lines) if ref_lines else "      (none)"

            # ── Collect boolean properties ─────────────────────────────────────
            bool_props = get_boolean_properties(meta_dir, entity)
            bool_lines: list[str] = []
            for bp in bool_props:
                req_marker = "[required]" if bp.required else "[optional]"
                bool_lines.append(f"      {req_marker} `{bp.path}`")
            bool_str = "\n".join(bool_lines) if bool_lines else "      (none)"

            # ── Collect date/time properties ───────────────────────────────────
            date_props = get_date_properties(meta_dir, entity)
            date_lines: list[str] = []
            for dp in date_props:
                req_marker = "[required]" if dp.required else "[optional]"
                date_lines.append(f"      {req_marker} `{dp.path}` (type={dp.type})")
            date_str = "\n".join(date_lines) if date_lines else "      (none)"

            wf_lines: list[str] = []
            for wf_state, paths in wf.items():
                for path in paths:
                    if path:
                        step_parts: list[str] = []
                        for s in path:
                            role_props = "; ".join(
                                f"{r}=[{', '.join(props[:5])}{',...' if len(props) > 5 else ''}]"
                                for r, props in s["writable_by_role"].items()
                            )
                            req_str = (
                                ", ".join(s["required_properties"])
                                if s["required_properties"]
                                else "none"
                            )
                            step_parts.append(
                                f"{s['action']}(roles={s['roles']}, required={req_str}, writable_by_role={{{role_props}}})"
                            )
                        steps_str = " → ".join(step_parts)
                        wf_lines.append(f"      reach '{wf_state}' via: {steps_str}")
                    else:
                        wf_lines.append(
                            f"      '{wf_state}' is the initial state (no actions needed)"
                        )
            wf_str = "\n".join(wf_lines) if wf_lines else "      (no workflow)"

            # ── Collect entity rules ─────────────────────────────────────────
            entity_rules = get_entity_rules(meta_dir, entity)
            # Deduplicate by (name, hook) — keep first occurrence (entityModel wins)
            seen_rules: set[tuple[str, str]] = set()
            unique_rules: list = []
            for r in entity_rules:
                key = (r.name, r.hook)
                if key not in seen_rules:
                    seen_rules.add(key)
                    unique_rules.append(r)
            rules_lines: list[str] = []
            for r in unique_rules:
                desc = r.description or "(no description)"
                cls = r.implemented_in_class or "(unknown class)"
                rules_lines.append(
                    f"      [{r.hook}] `{r.name}`: {desc} (class: {cls})"
                )
            rules_str = "\n".join(rules_lines) if rules_lines else "      (none)"

            creatable_lines: list[str] = []
            for role, props in creatable_by_role.items():
                props_str_c = ", ".join(props) if props else "(none)"
                creatable_lines.append(f"      role={role!r}: {props_str_c}")
            creatable_str = (
                "\n".join(creatable_lines) if creatable_lines else "      (none)"
            )

            entity_summaries.append(
                f"   Entity `{entity}`:\n"
                f"     Required properties: {required_str}\n"
                f"     Optional properties: {optional_str}\n"
                f"     Creatable properties (by role):\n{creatable_str}\n"
                f"     Ref properties (with referenced entity baseUrls):\n{ref_str}\n"
                f"     Boolean properties:\n{bool_str}\n"
                f"     Date/time properties (use java.time values — LocalDate/LocalDateTime/LocalTime, NOT Date):\n{date_str}\n"
                f"     Workflow state paths:\n{wf_str}\n"
                f"     Rules (lifecycle hooks that auto-compute or validate properties):\n{rules_str}"
            )

            # Determine base test class from the baseUrl prefix (group)
            group = get_entity_group(base_url)
            if group == "pm":
                base_test_class = "ProjectEntityTestBase"
                base_test_import = "com.gratex.bl.common.ProjectEntityTestBase"
                base_test_var = "PROJECT_ENTITY_BASE_TEST"
            elif group == "brq":
                base_test_class = "RequestTestBase"
                base_test_import = "com.gratex.bl.common.RequestTestBase"
                base_test_var = "REQUEST_BASE_TEST"
            else:
                base_test_class = "TestBase"
                base_test_import = "com.gratex.bl.common.TestBase"
                base_test_var = "BASE_TEST"

            # Store structured data for use in test generation
            entity_workflow_data[entity] = {
                "baseUrl": base_url,
                "group": group,
                "package": f"com.gratex.bl.ai.construction.{group}",
                "base_test_class": base_test_class,
                "base_test_import": base_test_import,
                "base_test_var": base_test_var,
                "required": ep.required,
                "optional": ep.optional,
                "creatable_properties": creatable_by_role,
                "ref_properties": [
                    {
                        "path": rp.path,
                        "entity": rp.entity,
                        "repository": rp.repository,
                        "required": rp.required,
                        "baseUrl": ref_base_urls.get(rp.path),
                    }
                    for rp in ref_props
                ],
                "boolean_properties": [
                    {
                        "path": bp.path,
                        "required": bp.required,
                    }
                    for bp in bool_props
                ],
                "date_properties": [
                    {
                        "path": dp.path,
                        "required": dp.required,
                        "type": dp.type,
                    }
                    for dp in date_props
                ],
                "workflow_paths": {
                    wf_state: [
                        [
                            {
                                "action": s["action"],
                                "roles": s["roles"],
                                "required_properties": s["required_properties"],
                                "writable_by_role": s["writable_by_role"],
                            }
                            for s in path
                        ]
                        for path in paths
                    ]
                    for wf_state, paths in wf.items()
                },
                "rules": [
                    {
                        "name": r.name,
                        "hook": r.hook,
                        "description": r.description,
                        "implemented_in_class": r.implemented_in_class,
                        "context_path": r.context_path,
                    }
                    for r in unique_rules
                ],
            }
        except Exception as exc:
            entity_summaries.append(
                f"   Entity `{entity}`: could not load metadata — {exc}"
            )
            group = get_entity_group(base_url)
            entity_workflow_data[entity] = {
                "baseUrl": base_url,
                "group": group,
                "package": f"com.gratex.bl.ai.construction.{group}",
                "base_test_class": "TestBase",
                "base_test_import": "com.gratex.bl.common.TestBase",
                "base_test_var": "BASE_TEST",
                "error": str(exc),
                "ref_properties": [],
            }

    entity_block = "\n".join(entity_info_lines)
    metadata_files = ", ".join(
        [f"`{meta_dir}/{entity}.json`" for entity in entities_list]
    )
    step3 = (
        f"1. Resolved entity metadata from `{meta_dir}/`:\n{entity_block}\n\n"
        f"   Metadata files: {metadata_files}"
    )

    summary_block = "\n\n".join(entity_summaries)
    step4 = (
        "2. Properties, workflow states, and rules identified from metadata:\n\n"
        f"{summary_block}\n\n"
        "   Notes:\n"
        "   - Exclude properties with `calculated` modifier — these are server-side computed values\n"
        "   - Required properties MUST be included in the create body\n"
        "   - Properties with `ref` modifier are foreign keys referencing other entities\n"
        "   - For each workflow action, note whether it requires a payload or accepts empty `[:]`\n"
        "   - Rules describe server-side lifecycle logic (init/input/save/read hooks):\n"
        "     * `init` rules run when the entity is first initialised — they may auto-populate fields\n"
        "       (e.g. generateId, calculatePath) so those fields do NOT need to be set in the test body\n"
        "     * `input` rules run on every write — they may derive or validate property values\n"
        "       (e.g. derivedDatesAndWorkingDays) so the derived properties can be omitted from the body\n"
        "     * `save` rules run on persist — they may copy or transform data automatically\n"
        "     * `read` rules run on fetch — they enrich the response (e.g. dmsUrl) and are irrelevant for creation\n"
        "   - Use rule descriptions to decide which properties to include or omit in the test body"
    )

    return {
        "mission_plan": state.get("mission_plan", []) + [step3, step4],
        "entity_workflow_data": entity_workflow_data,
        "counter": state.get("counter", 0) + 1,
        "mode": state.get("mode", "architect"),
        "model": state.get("model", "laguna-s-2.1"),
    }


def study_example_test(state: ConstructionTestWorkflowState):
    """Step 3: Study the skeleton template to understand test structure.

    Reads EntityConstructionTestSkeleton.groovy from the skill directory
    instead of looking for example tests in the test module.
    """
    skill_dir = os.path.dirname(__file__)
    skeleton_path = os.path.join(
        skill_dir, "../assets/EntityConstructionTestSkeleton.groovy"
    )

    skeleton_content = ""
    if os.path.exists(skeleton_path):
        with open(skeleton_path, "r", encoding="utf-8") as f:
            skeleton_content = f.read()

    plan_step = (
        f"3. Study the skeleton template to understand the test structure:\n"  # plan step 3
        f"   File: `{skeleton_path}`\n"
        f"   Skeleton content:\n"
        f"```groovy\n{skeleton_content}\n```\n\n"
        "   Pay attention to:\n"
        "   - Package declaration and imports\n"
        "   - `@CompileStatic` annotation on the class\n"
        "   - The explicit `private static final` base test field (e.g. `private static final TestBase BASE_TEST = new TestBase()`)\n"
        "   - `@BeforeAll snapshotLoad()` method pattern: load SQL dump, then call `/cache/release`\n"
        "   - How `TestContext.withUserAndApp(user, app, closure)` wraps all HTTP calls\n"
        "   - How `TestHttp.createEntity(url, body)` creates entities and `TestHttp.id(response)` extracts IDs\n"
        "   - How `TestHttp.updateWorkflowEntity(url, actionName, body)` transitions workflow states\n"
        "   - How `TestSnapshot.exportSql(sqlFile)` and `TestSnapshot.exportJson(jsonFile)` save snapshots\n"
        "   - How to get and iterate through test users\n"
        "   - How to create structure of entity body using the ENTITIES list pattern\n"
        "   - The `@AfterAll` pattern for saving the snapshot after test data is created\n"
        "   - The TODO placeholders that must be replaced with entity-specific values"
    )
    return createCommand(state, plan_step)


def _clean_generated_code(raw: str) -> str:
    """Strip markdown code fences and normalize trailing newline.

    Some LLMs wrap the generated Groovy source in markdown code fences
    (e.g. ```groovy ... ``` or ``` ... ```) despite the "no markdown
    fences" prompt instruction. This helper:

    1. Removes a leading fence line (```groovy or ```) if present.
    2. Removes a trailing fence line (```) if present.
    3. Ensures the code ends with exactly one trailing newline (a single
       empty line at the end of the file).
    """
    code = raw.strip()

    lines = code.splitlines()
    if lines and lines[0].strip().startswith("```"):
        lines = lines[1:]
    if lines and lines[-1].strip() == "```":
        lines = lines[:-1]

    # Drop any blank lines left immediately after an opening fence
    # (```groovy\n\npackage ...) so the file starts cleanly.
    while lines and lines[0].strip() == "":
        lines = lines[1:]

    code = "\n".join(lines).rstrip()
    return code + "\n"


def save_construction_test(state: ConstructionTestWorkflowState):
    """Step 4: Generate and save construction test — invoke LLM to produce the Groovy source."""
    entity_names = state["entity_names"]
    test_module = state["test_module"]
    first_entity = entity_names.split(",")[0].strip()
    class_name = first_entity[0].upper() + first_entity[1:] + "ConstructionTest"

    # Build the full plan so far as context for the LLM
    plan_so_far = "\n\n".join(state.get("mission_plan", []))

    # Serialize the structured workflow + ref data so the LLM has exact state names, action sequences,
    # roles, and ref-property info. Ref values are fetched at runtime by the generated test (RQL).
    entity_workflow_data: dict = state.get("entity_workflow_data", {})
    # Determine the base test class for the first (primary) entity
    first_entity_data = entity_workflow_data.get(first_entity, {})
    base_test_class = first_entity_data.get("base_test_class", "TestBase")
    base_test_import = first_entity_data.get(
        "base_test_import", "com.gratex.bl.common.TestBase"
    )
    base_test_var = first_entity_data.get("base_test_var", "BASE_TEST")
    group = first_entity_data.get("group", "other")
    package_name = first_entity_data.get(
        "package", f"com.gratex.bl.ai.construction.{group}"
    )

    wf_data_lines: list[str] = []
    for entity, data in entity_workflow_data.items():
        if "error" in data:
            continue
        wf_data_lines.append(
            f"Entity `{entity}` (baseUrl=`/{data.get('baseUrl', '?')}/`):"
        )
        wf_data_lines.append(
            f"  Base test class: `{data.get('base_test_class', 'TestBase')}` (import: `{data.get('base_test_import', 'com.gratex.bl.common.TestBase')}`, var: `{data.get('base_test_var', 'BASE_TEST')}`)"
        )
        wf_data_lines.append(
            f"  Required properties: {', '.join(data.get('required', []))}"
        )

        # Include creatable properties per role
        creatable_props: dict[str, list[str]] = data.get("creatable_properties", {})
        if creatable_props:
            wf_data_lines.append(
                "  Creatable properties (by role — use ONLY these in create body):"
            )
            for role, props in creatable_props.items():
                props_str = ", ".join(props) if props else "(none)"
                wf_data_lines.append(f"    - role={role!r}: {props_str}")

        # Include ref properties — values are fetched at runtime by the generated test (RQL)
        ref_props: list[dict] = data.get("ref_properties", [])
        if ref_props:
            wf_data_lines.append(
                "  Ref properties (fetch values at runtime via TestHttp.getRql / fetchCodes):"
            )
            for rp in ref_props:
                req_marker = "required" if rp.get("required") else "optional"
                prop_path = rp["path"]
                wf_data_lines.append(
                    f"    - `{prop_path}` ({req_marker}): "
                    f"entity=`{rp.get('entity', '?')}`, "
                    f"repo=`{rp.get('repository', '?')}`, "
                    f"baseUrl=`/{rp.get('baseUrl', '?')}/`"
                )

        # Include boolean properties
        bool_props: list[dict] = data.get("boolean_properties", [])
        if bool_props:
            wf_data_lines.append(
                "  Boolean properties (test will iterate over both true and false values):"
            )
            for bp in bool_props:
                req_marker = "required" if bp.get("required") else "optional"
                wf_data_lines.append(f"    - `{bp['path']}` ({req_marker})")

        # Include date/time properties — set with java.time values, never java.util.Date
        date_props: list[dict] = data.get("date_properties", [])
        if date_props:
            wf_data_lines.append(
                "  Date/time properties (set with java.time values — LocalDate for 'date', "
                "LocalDateTime for 'datetime', LocalTime for 'time'; NEVER java.util.Date / new Date()):"
            )
            for dp in date_props:
                req_marker = "required" if dp.get("required") else "optional"
                wf_data_lines.append(
                    f"    - `{dp['path']}` ({req_marker}, type={dp.get('type')})"
                )

        # Include rules so the LLM knows which properties are auto-computed
        rules: list[dict] = data.get("rules", [])
        if rules:
            wf_data_lines.append(
                "  Rules (server-side lifecycle logic — use to decide which properties to set):"
            )
            for rule in rules:
                desc = rule.get("description") or "(no description)"
                # Truncate long descriptions to keep the prompt concise
                if len(desc) > 200:
                    desc = desc[:197] + "..."
                wf_data_lines.append(f"    - [{rule['hook']}] `{rule['name']}`: {desc}")

        for wf_state, paths in data.get("workflow_paths", {}).items():
            for path in paths:
                if path:
                    actions = " → ".join(s["action"] for s in path)
                    wf_data_lines.append(
                        f"  State '{wf_state}': apply actions [{actions}]"
                    )
                else:
                    wf_data_lines.append(
                        f"  State '{wf_state}': initial state (no actions needed)"
                    )
    wf_data_block = "\n".join(wf_data_lines) if wf_data_lines else "(no workflow data)"

    # Check if properties parameter is empty (no key property scenario)
    properties_param = state.get("properties", "")
    is_no_key_property = not properties_param or properties_param.strip() == ""

    # Detect whether the (first/primary) entity has a workflow
    first_entity_workflow_paths = first_entity_data.get("workflow_paths", {})
    has_workflow = bool(first_entity_workflow_paths)

    # Build the appropriate prompt based on whether key properties are specified
    if is_no_key_property:
        ref_handling_instruction = (
            f"- Since NO key properties are specified, fetch ALL reference properties at runtime using RQL with limit(1):\n"
            f"  e.g., `List<String> refCodes = fetchCodes('/ref/entity/', 'limit(1)')`\n"
            f"- SPECIAL CASE: When a property references the `userInfo` entity, use `{base_test_var}.testUsers()` instead:\n"
            f"  * Pattern: `List<String> userInfoCodes = {base_test_var}.testUsers()`\n"
            f"- Extract the first code from each list: `String refCode = refCodes ? refCodes.first() : null`\n"
        )
        if has_workflow:
            ref_handling_instruction += (
                f"- Use `.each()` to iterate directly over `ENTITY_WORKFLOW_STATES` (do NOT use `.combinations()`):\n"
                f"  `ENTITY_WORKFLOW_STATES.each {{ wfEntry -> ... }}`\n"
                f"- Reference properties are used as single values, not in combinations"
            )
        else:
            ref_handling_instruction += (
                f"- The entity has NO workflow — do NOT define `ENTITY_WORKFLOW_STATES`, do NOT call `updateWorkflowEntity`.\n"
                f"- Create exactly ONE instance of the entity using the fetched single reference values.\n"
                f"- Do NOT use `.combinations()` or `.each()` over workflow states."
            )
    else:
        # Parse key properties from the properties parameter
        key_props = [p.strip() for p in properties_param.split(",") if p.strip()]
        ref_handling_instruction = (
            f"- Key properties (used in combinations): {key_props}\n"
            f"  * For each key ref property: fetch ALL available codes using `fetchCodes('/ref/entity/')`\n"
            f"  * SPECIAL CASE: If the ref property references `userInfo` entity, use `{base_test_var}.testUsers()` instead\n"
            f"  * Include these in `.combinations()` to create entities with all value combinations\n"
            f"- Non-key properties (NOT in combinations):\n"
            f"  * For each non-key ref property: fetch only first code using `fetchCodes('/ref/entity/', 'limit(1)')`\n"
            f"  * SPECIAL CASE: If the ref property references `userInfo` entity, use `{base_test_var}.testUsers()` instead\n"
            f"  * Use these as single values in entity creation\n"
        )
        if has_workflow:
            ref_handling_instruction += (
                f"- Use `.combinations()` over [ENTITY_WORKFLOW_STATES, keyProp1List, keyProp2List, ...] "
                f"to create one entity per combination of workflow state and key property values."
            )
        else:
            ref_handling_instruction += (
                f"- The entity has NO workflow — do NOT define `ENTITY_WORKFLOW_STATES`, do NOT call `updateWorkflowEntity`.\n"
                f"- Use `.combinations()` over [keyProp1List, keyProp2List, ...] (without workflow states) "
                f"to create one entity per combination of key property values."
            )

    generation_prompt = (
        f"You are a senior Groovy developer. Based on the following construction plan and "
        f"the EXACT workflow state data below, generate the complete Groovy test class source code.\n\n"
        f"EXACT WORKFLOW STATE DATA (use these state names, action sequences, ref IDs, and rules verbatim):\n"
        f"{wf_data_block}\n\n"
        f"PLAN:\n{plan_so_far}\n\n"
        f"REQUIREMENTS:\n"
        f"- Package: `package {package_name}` (group `{group}` — first segment of the entity baseUrl)\n"
        f"- Class name: `{class_name}`\n"
        f"- Annotate with `@CompileStatic`\n"
        f"- CRITICAL: Declare the base test class as an explicit field: `private static final {base_test_class} {base_test_var} = new {base_test_class}()`\n"
        f"  (CONSTANT_CASE field name; determined from entity baseUrl prefix: pm/* → ProjectEntityTestBase, brq/* → RequestTestBase, other → TestBase)\n"
        f"- Import the correct base test class: `{base_test_import}`\n"
        f"- If using `ProjectEntityTestBase`, call `{base_test_var}.init()` at the start of `@BeforeAll snapshotLoad()`\n"
        f"- When calling `entityRolesUsers(...)`, use `{base_test_var}.entityRolesUsers(...)` (the base test field)\n"
        f"- Import: `com.gratex.bl.test.TestSnapshot`, `TestContext`, `TestHttp`\n"
        f"- Import: `groovy.transform.CompileStatic`, `org.junit.jupiter.api.BeforeAll`\n"
        f"- Import: `org.junit.jupiter.api.AfterAll`, `org.junit.jupiter.api.Test`\n"
        f"- {'The test MUST iterate over ALL workflow states listed in EXACT WORKFLOW STATE DATA above' if has_workflow else 'The entity has NO workflow: do NOT define ENTITY_WORKFLOW_STATES, do NOT call updateWorkflowEntity, do NOT iterate over workflow states'}\n"
        f"- {'For each state, apply the exact action sequence listed to transition the entity into that state' if has_workflow else 'Create entity instances directly without any state transitions'}\n"
        f"- When writing a baseUrl in test code, ALWAYS add a leading and trailing slash: e.g. `'/base/url/'`\n"
        f"- CRITICAL: Use ONLY the properties listed in 'Creatable properties (by role)' in EXACT WORKFLOW STATE DATA\n"
        f"  when building the create body. Do NOT use properties outside this list, even if they are in Required or Optional.\n"
        f"  The creatable properties are pre-filtered by the framework to exclude auto-computed fields.\n"
        f"- DATE/TIME PROPERTIES: For every property listed under 'Date/time properties' in EXACT WORKFLOW STATE DATA,\n"
        f"  set its value using the matching `java.time` type — NEVER `java.util.Date` / `new Date()`:\n"
        f"  * `date` type → `LocalDate` (e.g. `LocalDate.now()`, `LocalDate.now().plusDays(n)`, `LocalDate.now().minusDays(n)`)\n"
        f"  * `datetime` type → `LocalDateTime` (e.g. `LocalDateTime.now()`, `LocalDateTime.now().plusDays(n)`)\n"
        f"  * `time` type → `LocalTime` (e.g. `LocalTime.now()`)\n"
        f"  * Import the required java.time class (`java.time.LocalDate`, `java.time.LocalDateTime`, `java.time.LocalTime`)\n"
        f"    when any date/time property is present.\n"
        f"{ref_handling_instruction}\n"
        f"- SPECIAL CASE: When a property references the `userInfo` entity (e.g., userInfoId, assignedUser, owner),\n"
        f"  use `{base_test_var}.testUsers()` instead of `fetchCodes(USER_INFO_URL)`:\n"
        f"  * Pattern: `List<String> userInfoCodes = {base_test_var}.testUsers()`\n"
        f"  * This applies to both key and non-key properties that reference userInfo\n"
        f"  * Check the `entity` field in the ref property metadata - if entity == 'userInfo', use testUsers()\n"
        f"  * CRITICAL: NEVER use a bare `baseTest.testUsers()` — always use `{base_test_var}.testUsers()` (the actual base test field name)\n"
        f"- When assigning fetched reference values to entity properties, use the Elvis operator (`?:`) to handle\n"
        f"  null/missing values gracefully, e.g. `body.property = fetchedCode ?: null` instead of `if (fetchedCode) body.property = fetchedCode`\n"
        f"- USE THE RULES listed in EXACT WORKFLOW STATE DATA to decide which properties to include in the body:\n"
        f"  * If an `init` rule description says it auto-generates or computes a property (e.g. generateId,\n"
        f"    calculatePath), do NOT set that property in the create/update body — the server fills it in.\n"
        f"  * If an `input` rule description says it derives or calculates a property from other fields\n"
        f"    (e.g. derivedDatesAndWorkingDays, defaultTimes), omit those derived properties from the body\n"
        f"    and instead set only the source properties that the rule reads from.\n"
        f"  * If a `save` rule copies data automatically, you do not need to duplicate that data manually.\n"
        f"  * Use the rule description text to understand the business logic and choose realistic test values\n"
        f"    for the source properties that feed into the rule.\n"
        f"- Include comment: `// Generated/modified by AI, used model `{state['model']}``\n"
        f"- Output ONLY the Groovy source code, no markdown fences, no explanation."
    )

    logger = get_logger()
    model_name = state.get("model", "laguna-s-2.1")
    logger.info(f"[save_construction_test] Starting test generation for entity: {first_entity}")
    logger.info(f"[save_construction_test] Using model: {model_name}")
    
    llm = getModel(model_name)
    
    # Log the complete prompt being sent to LLM
    system_message = "You are a senior Groovy developer. Output only valid Groovy source code."
    logger.info(f"[save_construction_test] === LLM INPUT START ===")
    logger.info(f"[save_construction_test] System Instruction:\n{system_message}")
    logger.info(f"[save_construction_test] Human Message (Generation Prompt):\n{generation_prompt}")
    logger.info(f"[save_construction_test] === LLM INPUT END ===")
    logger.info(f"[save_construction_test] Generation prompt length: {len(generation_prompt)} chars")
    
    logger.info(f"[save_construction_test] Invoking LLM for Groovy code generation...")
    
    ai_response = llm.invoke(
        [
            SystemMessage(content=system_message),
            HumanMessage(content=generation_prompt),
        ]
    )
    
    # Log the complete LLM response
    logger.info(f"[save_construction_test] === LLM OUTPUT START ===")
    response_content = ai_response.content if hasattr(ai_response, 'content') else str(ai_response)
    logger.info(f"[save_construction_test] Response:\n{response_content}")
    logger.info(f"[save_construction_test] === LLM OUTPUT END ===")

    generated_test = (
        ai_response.content.strip() if isinstance(ai_response.content, str) else ""
    )

    # Strip markdown code fences (opening ```groovy / ``` and closing ```) that some
    # LLMs wrap around the code despite the "no markdown fences" prompt instruction,
    # and normalize the file so it ends with exactly one trailing newline.
    generated_test = _clean_generated_code(generated_test)

    logger.info(f"[save_construction_test] Generated test code length: {len(generated_test)} chars")

    # ── Write the generated test file to disk ────────────────────────────────
    # test_module is passed as a full path (e.g., ".../gkov3/bl/src/test/groovy").
    # The group sub-folder is the entity baseUrl prefix (e.g. pm, brq).
    output_dir = os.path.join(
        test_module, "com", "gratex", "bl", "ai", "construction", group
    )
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, f"{class_name}.groovy")
    with open(output_path, "w", encoding="utf-8") as fh:
        fh.write(generated_test)
    logger.info(f"[save_construction_test] Test file written to: {output_path}")
    print(f"[save_construction_test] Written: {output_path}", file=sys.stderr)

    plan_step = (
        f"4. Generated construction test file written to disk:\n"  # plan step 4
        f"    - Location: `{output_path}`\n"
        f"    - Package: `package {package_name}` (group `{group}`)\n"
        f"    - Class name: `{class_name}`\n"
        f"    - The class MUST:\n"
        f"      * Be annotated with `@CompileStatic`\n"
        f"      * Declare the base test class as an explicit field: `private static final {base_test_class} {base_test_var} = new {base_test_class}()`\n"
        f"      * Import: `{base_test_import}`\n"
        f"      * Import: `com.gratex.bl.test.TestSnapshot`, `TestContext`, `TestHttp`\n"
        f"      * Import: `groovy.transform.CompileStatic`, `org.junit.jupiter.api.BeforeAll`\n"
        f"      * Import: `org.junit.jupiter.api.AfterAll`, `org.junit.jupiter.api.Test`\n"
        f"      * Include the AI-generated comment: "
        f"'Generated/modified by AI, used model `{state['model']}`'"
    )

    cmd = createCommand(state, plan_step)
    cmd.update["generated_test"] = generated_test
    return cmd


def finalize_mission(state: ConstructionTestWorkflowState):
    """Finalize: assemble the full plan into a single string for agent."""
    full_plan = "\n\n".join(state["mission_plan"])
    return {
        "mission_plan": [f"MISSION START:\n\n{full_plan}"],
        "messages": state.get("messages", []),
        "generated_test": state.get("generated_test", ""),
    }


# ─────────────────────────────────────────────────────────────────────────────
# 6. Build Graph
#    START → gather_entity_metadata → study_example_test
#         → save_construction_test → finalize → END
# ─────────────────────────────────────────────────────────────────────────────
builder = StateGraph(ConstructionTestWorkflowState)

builder.add_node(
    "gather_entity_metadata", gather_entity_metadata
)  # no LLM — reads metadata directly
builder.add_node("study_example_test", study_example_test)
builder.add_node("save_construction_test", save_construction_test)
builder.add_node("finalize", finalize_mission)

builder.add_edge(START, "gather_entity_metadata")
builder.add_edge("gather_entity_metadata", "study_example_test")
builder.add_edge("study_example_test", "save_construction_test")
builder.add_edge("save_construction_test", "finalize")
builder.add_edge("finalize", END)

langfuse = Langfuse(
    public_key=os.environ.get("LANGFUSE_PUBLIC", ""),
    secret_key=os.environ.get("LANGFUSE_SECRET", ""),
    host=os.environ.get("LANGFUSE_URL", ""),
)

langfuse_handler = CallbackHandler()

graph = builder.compile().with_config({"callbacks": [langfuse_handler]})


# ─────────────────────────────────────────────────────────────────────────────
# 7. CLI entry point
#    Usage: python skill.py <entity_names> <app>
#    Output: JSON with content (mission plan steps 1-4)
# ─────────────────────────────────────────────────────────────────────────────
async def run(entity_names: str, app_name: str, properties: str = "", 
              test_module: str = None, meta_dir: str = None, local_url: str = None,
              default_snapshot_sql: str = None) -> dict:
    logger = get_logger()
    logger.info(f"[run] Starting construction test generation")
    logger.info(f"[run] Entity names: {entity_names}")
    logger.info(f"[run] App name: {app_name}")
    logger.info(f"[run] Properties: {properties if properties else '(none)'}")
    
    # Load app configuration from parameters (from AGENTS.md via SKILL.md)
    app_config = load_app_config(app_name, test_module, meta_dir, local_url)
    skill_config = get_skill_config(default_snapshot_sql)
    logger.debug(f"[run] App config loaded: test_module={app_config.get('test_module')}")
    logger.debug(f"[run] Skill config: {skill_config}")

    logger.info(f"[run] Invoking workflow graph...")
    final_state = await graph.ainvoke(
        {
            "entity_names": entity_names,
            "app_name": app_name,
            "test_module": app_config.get("test_module", ""),
            "meta_dir": app_config.get("meta_dir", ""),
            "local_url": app_config.get("local_url", ""),
            "properties": properties,
            "mission_plan": [],
            "messages": [],
            "generated_test": "",
            "entity_workflow_data": {},
            "counter": 0,
            "mode": "architect",
            "model": "laguna-s-2.1",
        }
    )
    logger.info(f"[run] Workflow completed successfully")
    logger.info(f"[run] Generated test length: {len(final_state.get('generated_test', ''))} chars")
    
    return {
        "content": final_state["mission_plan"],
        "generated_test": final_state.get("generated_test", ""),
        "messages": final_state.get("messages", []),
    }


if __name__ == "__main__":
    import os

    # Initialize logging first
    logger = setup_file_logging()
    logger.info("=" * 80)
    logger.info("Construction Test Skill Started")
    logger.info("=" * 80)

    # ── ENV validation ────────────────────────────────────────────────────────
    _REQUIRED_ENVS = {
        "LITELLM_BASE_URL": "LiteLLM base URL (e.g. http://localhost:4000)",
        "LITELLM_API_KEY": "LiteLLM API key",
        "LANGFUSE_URL": "Langfuse host URL (e.g. http://localhost:3000)",
        "LANGFUSE_PUBLIC": "Langfuse public key",
        "LANGFUSE_SECRET": "Langfuse secret key",
    }
    _missing = [
        f"  {var}  — {desc}"
        for var, desc in _REQUIRED_ENVS.items()
        if not os.environ.get(var)
    ]
    if _missing:
        error_msg = "Missing required environment variables:\n" + "\n".join(_missing)
        logger.error(error_msg)
        print(
            json.dumps(
                {
                    "error": error_msg
                }
            )
        )
        sys.exit(1)
    logger.info("All required environment variables are set")
    # ─────────────────────────────────────────────────────────────────────────

    if len(sys.argv) < 3:
        error_msg = "Usage: python skill.py <entity_names> <app> [properties] [test_module] [meta_dir] [local_url]"
        logger.error(error_msg)
        print(
            json.dumps(
                {"error": error_msg}
            )
        )
        sys.exit(1)

    entity_names = sys.argv[1]
    app_name = sys.argv[2]
    properties = sys.argv[3] if len(sys.argv) > 3 else ""
    test_module = sys.argv[4] if len(sys.argv) > 4 else None
    meta_dir = sys.argv[5] if len(sys.argv) > 5 else None
    local_url = sys.argv[6] if len(sys.argv) > 6 else None
    
    logger.info(f"Command-line arguments parsed: entities={entity_names}, app={app_name}, properties={properties}, test_module={test_module}, meta_dir={meta_dir}, local_url={local_url}")

    try:
        result = asyncio.run(run(entity_names, app_name, properties, test_module, meta_dir, local_url))
        logger.info("Skill execution completed successfully")
        print(json.dumps(result, default=str, indent=2))
    except Exception as e:
        logger.exception(f"Skill execution failed with error: {e}")
        print(json.dumps({"error": str(e)}, default=str, indent=2))
        sys.exit(1)
