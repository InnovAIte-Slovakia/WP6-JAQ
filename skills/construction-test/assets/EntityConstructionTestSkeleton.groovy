// Modified by AI Kilo Code 7.4.22-gratex-016, used model gti-litellm/deepseek-v4-flash: renamed base test classes TestBase/RequestTestBase/ProjectEntityTestBase
// Modified by AI Kilo Code 7.4.22-gratex-016, used model gti-litellm/deepseek-v4-flash: collapsed baseEntityFields()/entitySpecificFields() back into a single entityBody() — the split hurt readability (all body properties now set in one place)
// SKELETON TEMPLATE — copy this file, rename it to <YourEntity>ConstructionTest.groovy,
// and replace every TODO placeholder with entity-specific values.
//
// BASE TEST CLASS SELECTION — choose ONE based on entity type (determined from controller.baseUrl in metadata):
//   - pm/ entities  → use PROJECT_ENTITY_BASE_TEST  (import com.gratex.bl.common.ProjectEntityTestBase)
//   - brq/ entities → use REQUEST_BASE_TEST         (import com.gratex.bl.common.RequestTestBase)
//   - all others     → use BASE_TEST                (import com.gratex.bl.common.TestBase)
//
// STYLE GUIDELINES (curated ruleset):
//   - The class Javadoc must be the LAST thing before @CompileStatic, directly adjacent to the
//     class declaration, AFTER all imports.
//   - ALL fields must be declared 'private static final' — never drop the 'private' or 'final'
//     modifiers when adapting this skeleton.
//   - ALL stateless private helper methods (entityBody(), applyWorkflowActions(),
//     fetchCodes()) MUST be declared 'private static' — the class holds no instance
//     state (every field is a static constant). Only the @Test method stays instance-level:
//     JUnit 5 rejects static @Test methods under the default PER_METHOD lifecycle.
//   - Set ALL body properties in ONE place — entityBody() — so the test stays readable.
//     entityBody() MUST take the refData parameter so that REQUIRED ref fields
//     (e.g. project.customer is a required ref to /pm/company/) can read it. A bare
//     out-of-scope variable inside a @CompileStatic class NEVER resolves — it fails compilation.
//   - Keep the static lifecycle methods (@BeforeAll, @AfterAll) BEFORE the instance @Test method.
//   - Keep generateEntities() small: build the body in entityBody() and apply workflow steps
//     in applyWorkflowActions().
//   - The file must end with a blank line before the final closing brace.
//   - Do NOT leave placeholder constants or variables in the generated file — remove every
//     unused TODO constant/variable once adapted.
//   - The package MUST include the entity group: `com.gratex.bl.ai.construction.<group>`,
//     where <group> is the first segment of controller.baseUrl (e.g. pm, brq, other).
//     Replace the <group> placeholder below with the actual group.
package com.gratex.bl.ai.construction.<group>

// TODO: replace the import below with the correct base test class for this entity (see comment above)
import com.gratex.bl.common.BASE_TEST
import com.gratex.bl.test.TestContext
import com.gratex.bl.test.TestHttp
import com.gratex.bl.test.TestSnapshot
import groovy.transform.CompileStatic
import io.restassured.response.Response
import org.junit.jupiter.api.AfterAll
import org.junit.jupiter.api.BeforeAll
import org.junit.jupiter.api.Test

import java.util.concurrent.ThreadLocalRandom
import java.util.concurrent.atomic.AtomicInteger
import org.slf4j.Logger
import org.slf4j.LoggerFactory

/**
 * Construction test for <YourEntity> — keep this Javadoc directly above the class annotation.
 * See the header comment of the skeleton for adaptation instructions; remove it when done.
 */
@CompileStatic
class EntityConstructionTestSkeleton {

    // Known-accepted for construction tests: they intentionally couple to base test classes
    // and only construct data.

    // TODO: replace TestBase with the correct base test class for this entity (see comment at top of file):
    //   - pm/ entities  → ProjectEntityTestBase
    //     (private static final ProjectEntityTestBase PROJECT_ENTITY_BASE_TEST = new ProjectEntityTestBase())
    //   - brq/ entities → RequestTestBase
    //     (private static final RequestTestBase REQUEST_BASE_TEST = new RequestTestBase())
    //   - all others     → TestBase
    //     (private static final TestBase BASE_TEST = new TestBase())
    // IMPORTANT: keep 'private static final' on the field and use CONSTANT_CASE
    // naming for it.
    private static final TestBase BASE_TEST = new TestBase()

    // TODO: set the correct REST endpoint for the entity
    private static final String ENTITY_URL = '/TODO/entity-name/'

    // TODO: add any additional URL constants needed (e.g. /lookup/reference endpoints/) — always private static final
    // private static final String LOOKUP_URL = '/common/some-lookup/'
    // private static final String PARENT_ITEM_URL = '/pm/project-item/'

    // TODO: these are EXAMPLE values — adapt them to the target entity/environment:
    // TEST_ROLE must be a role that can create this entity (see createRoles below);
    // TEST_APP is usually stable across entities; ACTION_* / PROP_* are entity-specific
    // workflow action and property names from the metadata.
    private static final String TEST_ROLE = 'TEST_ROLE'
    private static final String TEST_APP = 'app'
    private static final String ACTION_START_WORK = 'startWork'
    private static final String PROP_PROGRESS = 'progress'

    // Workflow state paths generated from entity metadata via get_workflow_states_actions_with_roles.
    // Each entry: state (target state), actions (list of steps to reach it).
    // Transition actions (cancel, startWork, complete, wait, backToWork, restartWork, approve,
    // backToInitial) have no permissions.write in metadata → writableByRole is empty for all roles.
    // Only update self-loop actions have non-empty writableByRole.
    private static final List<Map<String, Object>> ENTITY_WORKFLOW_STATES = new ArrayList<Map<String, Object>>([
            [state: 'initial', actions: [
                    [action: ACTION_START_WORK, roles: [TEST_ROLE], writableByRole: [:]],
                    [action: 'backToInitial',   roles: [TEST_ROLE], writableByRole: [:]],
            ]],
            [state: 'inProgress', actions: [
                    [action: ACTION_START_WORK, roles: [TEST_ROLE], writableByRole: [:]],
                    [action: 'update',          roles: [TEST_ROLE], writableByRole: [(TEST_ROLE): [PROP_PROGRESS]]],
            ]],
            [state: 'canceled', actions: [
                    [action: 'cancel', roles: [TEST_ROLE], writableByRole: [:]],
            ]],
            // TODO: add more sub-state path entries as needed to cover all required workflow states
    ])

    private static final Logger LOG = LoggerFactory.getLogger(EntityConstructionTestSkeleton)

    // TODO: only add the constants/fallback lists the entity body actually uses, e.g.:
    // private static final List<String> EMPTY_FALLBACK = [null]
    // private static final int DEFAULT_DAYS_BACK = 10
    // private static final int DEFAULT_DAYS_FORWARD = 30
    // private static final int MAX_RANKING = 1000
    // Do NOT keep unused constants in the adapted file.

    @BeforeAll
    static void snapshotLoad() {
        // Option 1: For project-based tests using ProjectEntityTestBase
        // PROJECT_ENTITY_BASE_TEST.init()
        
        // Option 2: For standard tests using TestBase (remove this if using Option 1)
        // TODO: replace TODO_PREVIOUS_DUMP_TEST with the actual class and adjust the dump file name
        BASE_TEST.init()
        TestContext.withUserAndApp(TestContext.getRandomUserInRole(TEST_ROLE), TEST_APP, () -> {
            File snapshotRoot = BASE_TEST.getSnapshotRoot(TODO_PREVIOUS_DUMP_TEST)
            File sqlFile = new File(snapshotRoot, 'TODO_previousDump.sql')
            TestSnapshot.reloadTables(sqlFile)
            
            TestHttp.post('/cache/release', null, [:])
        })
    }

    // IMPORTANT: keep @BeforeAll/@AfterAll (static) BEFORE the instance @Test method.
    @AfterAll
    static void snapshotSave() {
        if (!BASE_TEST.allTestRun()) {
            return
        }
        TestContext.withUserAndApp(TestContext.getRandomUserInRole(TEST_ROLE), TEST_APP, () -> {
            // TODO: replace EntityConstructionTestSkeleton with the actual class name
            //       and adjust the dump file names to match the entity
            File snapshotRoot = BASE_TEST.getSnapshotRoot(EntityConstructionTestSkeleton)
            TestSnapshot.exportSql(new File(snapshotRoot, 'TODO_entityConstructionDump.sql'))

        })
    }

    @Test
    void generateEntities() {
        // TODO: fetch all codes of key entities (fetch all codes for entities used in cartesian product),
        // e.g.:
        // List<String> someKeyCodes = fetchCodes(SOME_TYPE_URL)

        // TODO: fetch entities for ref types that need full map (e.g. for role resolution), e.g.:
        // List<String> parentItemCodes = fetchEntities(PARENT_ITEM_URL, "in(classType,(PRJ,MIL))").code as List<String>

        // TODO: fetch 1st code of ref entities (fetch only 1 code for entities used as single
        // references), e.g.:
        // List<String> someRefCodes = fetchCodes(SOME_REF_URL, 'limit(1)')

        // For optional refs, fall back to [null] so the cartesian product still iterates once
        // even when no entities of that type exist in the snapshot, e.g.:
        // List<String> someKeyList = someKeyCodes ?: EMPTY_FALLBACK
        // List<String> someRefList = someRefCodes ?: EMPTY_FALLBACK
        // TODO: add more fallback lists as needed — keep only variables you actually add to the
        // cartesian product below.

        // TODO: bundle all fetched values into ONE refData map (parameter object, e.g.
        // Map<String, Object> refData = new HashMap<>([someKeyCode: someKeyList.first()])) and
        // thread it through entityBody() — REQUIRED ref fields read it from the passed refData
        // parameter. Do NOT reference refData (or any fetched variable) in a method that does
        // not have it as a parameter — under @CompileStatic that is a compile error, not a
        // runtime null.

        // Full cartesian product: all workflow state paths × all ref lists
        List<List<Object>> combs = [
                ENTITY_WORKFLOW_STATES,
                // TODO: add fetched code/entity lists here, e.g. parentItemCodes, someKeyList, someRefList
        ].combinations()

        // Roles allowed to create the entity — from entity.json workflowModels[*].start.roles
        List<String> createRoles = [TEST_ROLE] // TODO: replace with actual create roles

        AtomicInteger entityCounter = new AtomicInteger(0)

        combs.each { wfEntry ->
            Map<String, Object> wfEntryMap = wfEntry as Map<String, Object>
            String targetState = wfEntryMap.state as String
            List<Map<String, Object>> actionSteps = wfEntryMap.actions as List<Map<String, Object>>

            int currentCount = entityCounter.incrementAndGet()

            List<String> usersInRole = BASE_TEST.entityRolesUsers(null, createRoles)
            String user = TestContext.randomUser(usersInRole)

            // TODO: once the refData map exists, pass it explicitly:
            //       Map<String, Object> body = entityBody(refData)
            Map<String, Object> body = entityBody()

            Map createdEntity = TestContext.withUserAndApp(user, TEST_APP, () -> {
                Response entity = TestHttp.createEntity(ENTITY_URL, body)
                String entityId = TestHttp.id(entity)
                TestHttp.getEntityMap("${ENTITY_URL}${entityId}")
            })

            applyWorkflowActions(createdEntity, actionSteps)

            LOG.info("Created Entity #{} in state '{}'.", currentCount, targetState)
        }
    }

    // Refactored by AI Kilo Code 7.4.22-gratex-016, used model gti-litellm/deepseek-v4-flash:
    // fetched references bundled into one refData map to avoid the LongParameterList smell.
    // Modified by AI Kilo Code 7.4.22-gratex-016, used model gti-litellm/deepseek-v4-flash:
    // body building collapsed into a single entityBody() — previously split into
    // baseEntityFields()/entitySpecificFields(), which hurt readability for entities with
    // large bodies (fields had to be assembled from two methods). ALL body properties are
    // now set in ONE place.
    /**
     * Composes the creation body for one entity. Set ALL properties here — required
     * identifier (name), every metadata-required property (often REFERENCES, e.g.
     * project.customer is a required ref to /pm/company/), and any entity-specific fields
     * (parentItem, startDate, dueDate, ranking, note). This keeps the whole body readable
     * in a single location, even for entities with many properties.
     *
     * CAUTION: a bare variable that is not a method parameter (e.g. referring to refData inside
     * a method that does not declare it) does NOT resolve under @CompileStatic and breaks the
     * build — so every fetched reference is read from the threaded refData parameter.
     */
    private static Map<String, Object> entityBody(Map<String, Object> refData = [:]) {
        return new LinkedHashMap<String, Object>([
                // TODO: add REQUIRED ref fields, e.g. customer: refData.customerCode
                // TODO: add remaining entity-specific fields, e.g. parentItem, startDate,
                //       dueDate, ranking, note
                //
                // DMS attachments rule: a dmsId is NEVER invented or hardcoded (e.g.
                // 'dms-attachment-1' does not exist and fails at creation). It must come from a
                // real upload — call TestHttp.postDms(path) INSIDE a TestContext.withUserAndApp
                // block (every TestHttp call must run under an auth context); it reads a file
                // from the test classpath and returns the uploaded dmsId; guard the attachments
                // list on the returned id (empty when upload fails), e.g.:
                // String dmsId = TestContext.withUserAndApp(
                //         TestContext.getRandomUserInRole(TEST_ROLE), TEST_APP,
                //         () -> { return TestHttp.postDms('snapshot/InitDump/emptyDump.json') })
                // note: [
                //         type        : refData.noteTypeCode,
                //         attachments : (dmsId && refData.docTypeCode)
                //                 ? [[docType: refData.docTypeCode, dmsId: dmsId] as Map<String, String>]
                //                 : [],
                // ],
                //
                // @CompileStatic pitfall: never use `list << [docType: x, dmsId: y]` on a
                // typed List<Map<String, String>> — the map literal has raw LinkedHashMap type,
                // so the static compiler cannot resolve DefaultGroovyMethods.leftShift and fails
                // with "'leftShift' ... cannot be applied". Always cast the map literal to the
                // element type (e.g. `[docType: x, dmsId: y] as Map<String, String>`) before the
                // shift, or build the map into a variable typed Map<String, String> first.
        ])
    }

    /**
     * Applies the workflow action steps needed to reach the target state. For each action step,
     * picks a random role from the step's roles list to execute it, then sends an update payload
     * with any writable properties for that role. Extracted to keep generateEntities() small.
     */
    private static void applyWorkflowActions(Map createdEntity, List<Map<String, Object>> actionSteps) {
        actionSteps.each { stepMap ->
            String actionName = stepMap.action as String
            List<String> stepRoles = stepMap.roles as List<String>
            Map<String, List<String>> writableByRole = stepMap.writableByRole as Map<String, List<String>>

            String execRole = stepRoles[ThreadLocalRandom.current().nextInt(stepRoles.size())]
            List<String> usersInRole = BASE_TEST.entityRolesUsers(createdEntity, [execRole])
            String actionUser = TestContext.randomUser(usersInRole)

            TestContext.withUserAndApp(actionUser, TEST_APP, () -> {
                TestHttp.updateWorkflowEntity("${ENTITY_URL}${createdEntity.code}", actionName, [:])

                // Build update payload ONLY from writable properties this role is actually
                // granted in ENTITY_WORKFLOW_STATES above (writableByRole). Keep one branch per
                // granted property and DELETE everything else — an update of a property the
                // workflow does not grant is rejected at runtime, so leftover example branches
                // are dead code (unused constants).
                List<String> newProps = writableByRole?.get(execRole) ?: []
                if (newProps) {
                    Map<String, Object> updateBody = [:]
                    // Example branch — REPLACE it with branches for the properties your
                    // workflow grants, or DELETE the whole if-block when no action is
                    // writable for this entity (many transition-only workflows grant none).
                    if (newProps.contains(PROP_PROGRESS)) {
                        updateBody.progress = 0.5
                    }
                    // TODO: add handling ONLY for other writable properties of this entity
                    if (updateBody) {
                        TestHttp.updateEntity("${ENTITY_URL}${createdEntity.code}", updateBody)
                    }
                }
            })
        }
    }

    // TODO: uncomment this helper once generateEntities() actually fetches reference codes —
    // do NOT keep unused private methods in the adapted file.
    //
    // private static List<String> fetchCodes(String url, String rql = '') {
    //     return TestContext.withUserAndApp(TestContext.getRandomUserInRole(TEST_ROLE), TEST_APP, () -> {
    //         List<Map<String, Object>> response = TestHttp.getRql(url, rql)
    //         response.collect { Map<String, Object> entry -> entry.code as String }
    //     })
    // }

}
