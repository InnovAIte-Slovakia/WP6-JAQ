# GDF3 metadata for generating tests

This document outlines the metadata sources that have to be loaded to generate the automated test scripts in GDF3 framework for application entities specified in prompt using provided metadata.

## GDF3 Framework documentation

*   **Metadata Documentation (`.kilo/bindings/gdf3/doc/metadata.md`)**: This document describes the metadata structure of JSON structure definition files. It contains the GDF3 framework's core concepts, including entity modeling (objects, arrays, properties, oneOf), common and specific modifiers (e.g., `required`, `calculated`, `ref`, `enum`), workflow models, execution closures (rules, validations, predicates), permission configuration, and GDF3 data type binding.
*   **RQL Documentation (`.kilo/bindings/gdf3/doc/rql.md`)**: This document describes the GDF3 framework's RQL syntax used to query entities via HTTP get methods.

## GDF3 JUnit5 Test API

The project already utilizes a test helper API located in `shared/spring-boot-libs/core-test/src/main/groovy/com/gratex/bl/test`. This API is built on **RestAssured**, simplifying integration.

Key components:
*   [`TestContext.groovy`](shared/spring-boot-libs/core-test/src/main/groovy/com/gratex/bl/test/TestContext.groovy): Manages test environment info, application connection details, user credentials, and authentication types.
*   [`TestAuth.groovy`](shared/spring-boot-libs/core-test/src/main/groovy/com/gratex/bl/test/TestAuth.groovy): Handles authentication mechanisms (Basic, OpenID, JWT) and provides `createAuthenfiticatedRequest()` for pre-configured `RequestSpecification` objects.
*   [`TestHttp.groovy`](shared/spring-boot-libs/core-test/src/main/groovy/com/gratex/bl/test/TestHttp.groovy): Offers static helper methods for calling REST services (`post`, `get`, `put`, `delete`, `createEntity`, `updateEntity`, `updateWorkflowEntity`, `getEntity`) that leverage `TestAuth` and `TestContext`. These methods directly return `io.restassured.response.Response` objects. In addition there are methods for reading one entity content `getEntityMap` returning java Map, method for searching entities `getRql` that returns java List<Map> of entities by RQL filter, method for uploading binary file `postDms` returning dmsId, and simple methods `location` for extracting location and `id` for extracting entity id from the response.

### TestHttp Method Signatures

The following are the correct method signatures for TestHttp. Always use these signatures when generating tests:

#### CRUD Operations
- **`createEntity(String location, Map body, int statusCode = 201)`** - Creates an entity
  - `location`: Relative URL
  - `body`: Map containing entity properties
  - Returns: `Response`

- **`updateEntity(String location, Map body, int statusCode = 201)`** - Updates an entity
  - `location`: Entity location
  - `body`: Map containing properties to update
  - Returns: `Response`

- **`getEntity(String location, int statusCode = 200)`** - Gets a single entity
  - `location`: Entity location
  - Returns: `Response`

- **`getEntityMap(String location, int statusCode = 200)`** - Gets entity as Map
  - `location`: Entity location
  - Returns: `Map`

#### Workflow Operations
- **`updateWorkflowEntity(String location, String action, Map body, int statusCode = 201)`** - Applies workflow action
  - `location`: Entity location
  - `action`: Workflow action name
  - `body`: Map containing action payload (can be empty `[:]`)
  - Returns: `Response`

#### Search Operations
- **`getRql(String relUrl, String rql)`** - Searches entities using RQL
  - `relUrl`: Base URL
  - `rql`: RQL query string
  - Returns: `List<Map>`

#### Utility Methods
- **`id(Response response)`** - Extracts entity ID from response
  - `response`: Response from createEntity/updateEntity/getEntity
  - Returns: `String` (entity ID)

- **`location(Response response)`** - Extracts entity location from response
  - `response`: Response from createEntity/updateEntity/getEntity
  - Returns: `String` (relative URL)

- **`postDms(String resourcePath)`** - Uploads a DMS document
  - `resourcePath`: Path to file in test resources
  - Returns: `String` (dmsId)

#### Generic HTTP Methods
- **`post(String relUrl, Headers headers = null, Object body = null)`** - Generic POST
- **`get(String relUrl, Headers headers = null)`** - Generic GET
- **`put(String relUrl, Headers headers = null, Object body = null)`** - Generic PUT
- **`delete(String relUrl, Headers headers = null)`** - Generic DELETE

### Important Notes

1. **getEntity takes a single location parameter**: Use `TestHttp.getEntity('/url/entityCode')` NOT `TestHttp.getEntity('/url/', 'entityCode')`

2. **updateWorkflowEntity takes location, action, and body**: Use `TestHttp.updateWorkflowEntity('url/entityCode', 'startWork', [:])` - the location includes the entity ID

3. **createEntity returns 201 by default**: The status code is 201 for creation

4. **getRql returns List<Map>**: Use this to find entities before creating related entities

**Integration with Test Helper API**:
The existing helpers are already integrated with RestAssured. To use them:
1.  **Derive each test class from com.gratex.gko.test.BaseTest**: This will ensure the authentication is set up correctly using the global `TestEnvironmentConfigProvider`.
2.  **Set User and Application Context**: Use `TestContext.withUserAndApp("username", "app_name", { /* test code */ } as Callable)` to define the scope for requests within given user and application name.
3.  **Use `TestHttp` CRUD Methods**: Use `TestHttp` methods `createEntity`, `updateEntity`, `delete`, `getEntity` for common CRUD operations. Apply **RestAssured** asserts on the returned Response object.
4.  **Use `TestHttp` Search Method**: Use `getRql` for searching entities in database using RQL syntax.
5.  **Use `TestHttp` Workflow Method**: Use `updateWorkflowEntity` for applying workflow action other than `update`. Method  `updateWorkflowEntity` calls the generic REST post method from OpenAPI specification with additional `action` parameter in url. `update` action in workflow is by convention applied by calling simpler `updateEntity` method. For specific workflow state if action update is not defined then updating entity is not allowed in that state.
6.  **Use `TestHttp` Generic Methods**: Use generic `post`, `put`, `get` HTTP methods for non standard API calls that are not entity CRUD operations.
7.  **Get `TestHttp` Location**: Use `location` method to extract and store entity relative url (entity location) from response of previous `createEntity`, `updateEntity`, `updateWorkflowEntity`, `getEntity` call.
8.  **Get `TestHttp` Entity Id**: Use `id` method to extract and store entity id (primary key) from from response of previous `createEntity`, `updateEntity`, `updateWorkflowEntity`, `getEntity` call.

## GDF3 entity metadata stored in structure definition files

Analyze metadata for entities specified in prompt. At first find and identify relevant entities to limit the scope needed for generating specific test script. Then read the structure definition files for those entities. Structure definition files describe logical interface to application web services. The meaning of metadata is described in GDF3 Framework documentation. The underlying GDF3 test API handles all configurations needed to connect to application web services or SQL databases so you should focus on generating business logic of test.

*   **Application Structure Files (`gkov3/meta/metadataExport/`)**: This folder contains JSON files that provide the concrete definition of all application entities, including its `controller.baseUrl`, `entityModel` (properties, rules, predicates), and `workflowModels` (states and actions). Load only metadata files related to entities specified in prompt.

Each entity has a structure definition json file in metadata folder with name equal to entity name and .json extension.

1.  **Endpoint Discovery**: Identify entity base url from provided structure definition json file or files.
2.  **Request/Response Schema Discovery**: Read entity data model and analyze all metadata modifiers to generate realistic values in test script payloads. Identify input payload for `createEntity` and `updateEntity`. Always exclude properties calculated on the server.
3.  **Foreign Key References Discovery**: Identify all foreign key references in structure file in property `ref` modifiers. Each foreign key value must contain entity Id from referenced entity which can be looked up by RQL query  using search method `getRql`. Load referenced entity structure definition json file to identify foreign entityId property, its baseUrl and other property specifications that may be used in RQL query filter. Always use entity Id returned from `getRql` as input value for the foreign key.
4.  **Workflow Action Model Discovery**: If entity is controlled by the workflow then its definition is found under `workflows` tag in structure definition file. Each workflow action may define optional structure model that validates the payload when action is applied by calling function `updateWorkflowEntity`. Empty model on action means empty payload is required when applying action. Typically specific model on actions update restricts how entity can be updated in specific workflow state in addition to generic update schema validation defined in OpenAPI specification.
