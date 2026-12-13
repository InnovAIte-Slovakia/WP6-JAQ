# GDF3 entity json metadata file description

Business layer application written in GDF3 framework can provide runtime metadata saved in json format. Each business entity is saved in a separate json metadata file where each metadata file describes entity data model and optionally list of workflow models. If workflow models are provided it means entity lifecycle is controlled by one of those workflow models selected in application runtime depending on the application business logic.

Both entity data model and workflow models can be extended with business code attached to any allowed level in form of closures. Closures can be of type rule, validation or predicate. The GDF3 framework runtime is responsible of executing the closures based on the closure type and the level where it is attached.

If entity is exposed as JSON REST interface on the web server then metadata file contains optional section controller with additional information about public REST interface

Hierarchy of structures in json metadata file is as follows :


```plantuml
@startmindmap
top to bottom direction
* JSON model
** controller
** collection
** entityModel
*** object (building block)
**** objectProperties
***** property (building block)
***** object (building block)
****** objectProperties
****** additionalProperties
***** array (building block)
****** items
***** oneOf (building block)
****** types
**** additionalProperties
** workflowModels
*** workflow
**** states
***** actions
****** gatewayExclusive
****** followUp
@endmindmap
```

# Entity model

Entity model describes hierarchical structure of data that can be directly serialized and deserialized to json format. Entity model consists of the following basic building blocks:

* object - object is a name,value container for other basic building blocks and is serialized as json object
* array - list of other basic building blocks that is serialized to json array
* property - simple data type property where data type is one of the following [GDF3 simple data type binding](#gdf3-simple-data-type-binding) and is serialized as simple json value
* oneOf - represents a choice of object building blocks where specific choice is selected in runtime by property tagged with enumValue modifier containing list of possible values for given choice


## Common terms and definitions

Each building block is defined in more detail by set of modifiers. All modifiers with some value are serialized in json metadata file, optional modifiers with no value are not serialized and have some default value.

Each building block represents an item in data model serialized as json.

## Common modifiers

Here is the list of modifiers common for all basic building blocks:

* type - string value modifier, defines the type of item where value can be type of building block like object, array, oneOf or in case of property item it is the simple data type specified as one from the table in chapter [GDF3 simple data type binding](#gdf3-simple-data-type-binding)
* required - boolean flag modifier, if true item is required or false if it is optional. Default value is false.
* name - string value modifier, short business name of the item.
* description - string value modifier, long business description of the item
* persistent - boolean flag modifier, if true item is stored in the persistent database storage otherwise it is false. Default value is true. If item is not persistent then all sub items are not persistent too.
* calculated - boolean flag modifier, if true item is calculated in the backend server logic hence client cannot send such calculated item value. Calculated items are read only for application clients. Default value is false. If item is calculated then all sub items are calculated too.
* internal - boolean flag modifier, if true item is not exposed to client at all for both reading and writing. Internal items are calculated in the backend server logic. Default value is false. If item is internal then all sub items are internal too.
* framework - boolean flag modifier, if true item is considered as infrastructure or technical value and has no business meaning. Default value is false. 
* saveNullValues - boolean flag modifier, if true item and its sub items are saved in json format even if they contain null value otherwise null values are excluded from json value. Default value is false. 


## Property modifiers

Here is the list of modifiers for property building block:


* entityId - boolean flag modifier, if true property is part of unique identifier(primary key) for the entity json model. Default value is false.
* generated - boolean flag modifier, if true property is generated on the backend server. Default value is false. This flag makes sense only for properties with data types objectId, int32 and int64. For objectId property the new UUID is generated while for int32 and int64 properties the next integer value ( max value + 1) is generated.
* identity - boolean flag modifier, if true property value is generated on the database server using the relational database server internal identity column.
* itemId - boolean flag modifier, if true property is unique identifier inside json array. It means property marked as itemId belongs to the object building block which is under array building block or the property's object building block is under oneOf building block which is under array building block. Default value is false.
* ref - sub object modifier, contains configuration of referential integrity. Property marked with ref modifier represents the foreign key and its value must be one of the primary keys from referenced entity.
  + repository - string value modifier, contains the name of repository which represents a data source for referenced entities. By naming convention repository name consists of entity name and 'Repository' suffix.
  + entity - string value modifier, contains the name of entity which represents a data source for referenced entities. The referenced entity model can be found in the JSON file with the same name and json extension.
  + data - list of object values modifier, contains data source of referenced entities defined as static list of object values. Object values contain by convention the primary key in column code and description 
  + checkConstraint - boolean flag modifier, if true value is validated if it is one of the primary keys from referenced entity repository otherwise the validation is skipped. Default value is true. 
  + checkConstraintDiff - boolean flag modifier, if true value is validated against referenced entity repository only if the new value and the original value are different otherwise the validation is always applied. Default value is true. 
  + cascadeDelete - boolean flag modifier, if true the deletion of entity in referenced entity repository causes deletion of all entities where foreign key value is equal to primary key value otherwise nothing is deleted.
  + errorMessage - string value modifier, defines the custom business message displayed to client when referential integrity validation fails.
  + resolve - list of strings modifier, contains names of properties from referenced entity model that are returned to client along with foreign key value to provide business display names or other property values.
  + overrideResolve - boolean flag modifier, if false resolve list of property names is merged with default resolve properties from referenced entity otherwise resolve list in reg configuration replaces those resolve properties from referenced entity. Default value is false.
* resolve - boolean flag modifier, if true property value is by default returned to client when entity is referenced by referential integrity configuration
* enum - list of strings modifier, defines non empty list of available simple type values the property can contain. Enum modifier is often used to determine one of the object types under oneOf building block. In this case each object type under oneOf building block must contain property marked with both flag oneOfId and enum modifier containing distinct available values.
* oneOfId - boolean flag modifier, if true property is used to determine one of the object types under oneOf building block. In this case the property must contain the enum modifier too.
* default - any type modifier, defines property default value provided by backend server if client does not send the value.
* columnName - string value modifier, name of physical database column name if the default property id cannot be used e.g. due to specific database column name restrictions.
* importName - string value modifier, name used to bind column with property when data are imported from external column based data sources like Excel or CSV format.
* regexp - string value modifier, regular expression pattern the item value must satisfy. This modifier is available only for string type property.
* localized - boolean flag modifier, if true property contains multiple localized values for each language supported by application. This flag is available only for properties of type string.
* format - string value modifier, generates property format modifier in json schemas used to validate entity json data. As a result the property value must satisfy the defined format.
* dbRequired - boolean flag modifier, if true property is required in physical database model but needn't to be required for client. It means if client does not send the value the value is calculated on the backend server. Default value is false.
* dmsId - boolean flag modifier, if true property is identifier in DMS subsystem. Property marked as dmsId is handled specifically in GDF3 framework. Default value is false.
* maxLength - integer type modifier, for variable length types like string and binary determines the maximum number of characters or bytes. Default value is 512.
* minLength - integer type modifier, for variable length types like string and binary determines the minimum number of characters or bytes. Default value is 0.
* multipleOf - decimal type modifier, for decimal point numbers defines the value must be multiple of a given number in multipleOf modifier. This modifier is inspired by the json schema multipleOf constraint. Using multipleOf modifier the precision of decimal value can be specified if multipleOf is a negative power of 10. 
* precision - integer type modifier, for decimal point numbers defines maximum allowed number of digits after the decimal point. For decimal data type the default value is 4. For currency data type the default value is 2.
* minimum - number type modifier, for number data types defines the value must be greater than or equal to minimum modifier. 
* maximum - number type modifier, for number data types defines the value must be less than or equal to maximum modifier. 
* exclusiveMinimum - number type modifier, for number data types defines the value must be greater than exclusiveMinimum modifier. 
* exclusiveMaximum - number type modifier, for number data types defines the value must be less than exclusiveMaximum modifier. 
* minLengthSearch - integer type modifier, represents minimum number of characters required to execute a search that includes given property in top level filter in where condition.
* partitionByMonthStart - date type modifier, in time based partition pattern this modifier specifies the date of the first partition created. By default partitions for next 10 years are created.
* partitionByMonthSpan - integer type modifier, specifies number of months per time partition. Default value is 1.


## Object modifiers

Here is the list of modifiers for object building block:

* objectProperties - object type modifier, contains the named collection of sub building blocks of type property, object or array.
* indexes - list of object type modifier, contains list of database indexes that should be created if entity is persisted to the physical database model.
  + name - string value modifier, name of the index used to generate the physical database index
  + fields - list of string modifier, contains list of property names included in the index
  + unique - boolean flag modifier, if true the index is generated as unique physical database index otherwise index is non unique. Default value is false.
  + text - boolean flag modifier, if true the index is generated as full text search physical database index where string values are searched by individual words contained in the value otherwise index is the standard index. Default value is false.
  + filter - string value modifier, contains where condition for partial expression database index
  + drop - boolean flag modifier, if true the physical database index will be dropped otherwise index will be created. Default value is false.
  + applicationUniqueCheck - boolean flag modifier, if true the application executes additional select to find the duplicate values before data are saved and can provide better human readable business message about the duplicity. Default value is false.
* subCollection - object type modifier, defines the properties for separate physical database table where the current object data are stored.
  + name - string value modifier, full table name or suffix for the main physical database table name generated for the object type
  + global - boolean flag modifier, if true the subCollection table name is global for the application and the subCollection name contains full table name. If false entity table name is in the scope of entity and main physical table name is combined from entity table as prefix and subCollection name as suffix. Default value is false.
  + lazyLoad - boolean flag modifier, if true the data for the object are loaded lazily on demand otherwise data are loaded automatically. Lazy loading can optimize performance by improving default data load. Default value is false.
* columnName - string value modifier, physical database column prefix added to all object properties if the default object name cannot be used e.g. due to specific database 
* additionalProperties - object type modifier, additional properties are properties with names not included in objectProperties. If additionalProperties modifier is defined than additional properties are allowed and each additional property must be of type specified by additionalProperties.
* boolean additionalPropertiesAny - boolean flag modifier, if true additional properties are allowed and can be of any type. Additional properties are properties with names not included in objectProperties.
* maxItems - integer type modifier, if additional properties are allowed then maxItems limits the maximum number of all properties in object.
* projectionExcludeReadProperties - List of string modifier, contains list of properties that are by default excluded when entity list is read for client and client did not specify the projection. This is an optimization modifier to reduce the data returned to client.
* projectionExcludeProperties - List of string modifier, contains list of properties that are by default excluded when entity detail is read for client and client did not specify the projection. This is an optimization modifier to reduce the data returned to client.
* projectionIncludeProperties - List of string modifier, contains list of properties that are by default included when entity is read for client and client did not specify the projection. Here all properties not included are automatically excluded. This is an optimization modifier to reduce the data returned to client.
* versionInterval - boolean flag modifier, if true object must contain exactly two date properties from and to which represent the validity date interval. Default value is false. 
* classModelSplit - boolean flag modifier, if true the class model generated in technical documentation is split to separate class diagrams from the current object to its sub objects. Default value is false. 
* classModelLeftRight - boolean flag modifier, if true the class model generated for current object and its sub objects in technical documentation uses the left to right layout otherwise the top to bottom layout is used. Default value is false. 
column name restrictions.
* beanPath - string value modifier, path containing namespace and bean name where object is defined in java.
* className - string value modifier, name of class in java used to serialize and deserialize the object data.
* baseClass - string value modifier, name of the base class for class in java used to serialize and deserialize the object data.
* useJavaClass - boolean flag modifier, if true and the class for serialization and deserialization is found then this class is used otherwise the serialization and deserialization to generic java map and list structures are used. Default value is true.
* generateJavaClass - boolean flag modifier, if true the serialization and deserialization class generator generates the class for current object otherwise the class generating is skipped. Default value is true.


## Array modifiers

Here is the list of modifiers for array building block:

* items - object type modifier, contains the data type definition for the items in array. The data type can be object, property or oneOf. 
* minItems - integer type modifier, specifies the minimum number of items in the array
* maxItems - integer type modifier, specifies the maximum number of items in the array


## OneOf modifiers

Here is the list of modifiers for oneOf building block:

* types - list of object type modifier, contains the list of object data type definitions that specify all the exclusive options for data in the runtime. Each object type inside oneOf data type must contain its enum modifier that allows to identify the option for data type.
* className - string value modifier, name of class in java used to serialize and deserialize the all options for the underlying object data.
* classModelSplit - boolean flag modifier, if true the class models generated in technical documentation are split to separate class diagrams for all the object type options. Default value is false. 


# Workflow model

Workflow model describes the human workflows evaluated on entities in GDF3 framework. Workflow model consists of workflow states on the top level. Entity controlled by the workflow model can be only in one of the workflow states at the time. Workflow state is persisted in the entity model. Entity can support only one main workflow but in general any number of parallel side or sub workflows can be configured on the entity to support more complex business workflows.

Workflow state can be changed by applying one of the actions configured on the source state. Each action can have configured the target workflow state which is set after applying the action. If target state is not specified on the action then workflow state remains the same. Workflow starts by applying action start with mandatory target state defined on the workflows top level.

## Common modifiers

Here is the list of modifiers for all types of workflow items on any level:

* name - string value modifier, short business name of the workflow item.
* description - string value modifier, long business description of the workflow item

## Workflow

Workflow represents the root level in workflow hierarchical workflow definition. Here is the list of modifiers for workflow root level:

* states - object type modifier, contains the named collection of workflow state definitions.
* start - object type modifier, defines the mandatory entry point where the workflow is started. If start action is not available e.g. due to business reasons or not enough permissions workflow is not started.
* history - boolean flag modifier, if true the workflow persists history of all state transitions in the workflow. Default value is false. 
* updateInfo - boolean flag modifier, if true the workflow engine provides extended information for the client about available actions from the current state. Extended information for each action describes what entity properties are allowed to send by client and which of them are mandatory in the context of the current user, entity data and current workflow         ctx.valueMap.fileName = ctx.valueMap.renameFileNamestate and action. If the value is false only basic action id and action display name are provided for the client. Default value is false.
* events - object type modifier, contains the named collection of workflow actions that are executed by workflow event. Workflow events are events scheduled for specific time to the future by application logic and are handling the cases when user is inactive for defined time span.
* actions - object type modifier, contains the named collection of workflow global action definitions. Global actions are available in any workflow state as an addition to the actions defined on the workflow state level.

## Workflow state


Workflow actions represent the top level under the root level in workflow hierarchical workflow definition. Here is the list of modifiers for workflow state top level:

* requiredProperties - list of string type modifier, contains list of properties that must have value when given target workflow state is set by a workflow action.
* actions - object type modifier, contains the named collection of workflow state action definitions available to execute on the given source state. 

## Workflow action

Workflow actions allows transitions from source to target workflow state. Here is the list of modifiers for workflow action:

* state - string value modifier, contains target workflow state which is set as the current state after applying the action.
* componentId - string value modifier, contains specific action component with additional business logic that is applied when action is executed. Currently allowed values are gatewayExclusive and followUp.
* internal - boolean flag modifier, if true the action is not visible to client but still client can execute it otherwise action meta data are provided to client. Default value is false.
* skipHistory - boolean flag modifier, if true the action execution is not stored in workflow history. Default value is false.
* delete -  boolean flag modifier, if true the action at the end deletes the entity controlled by the workflow. Default value is false.

## Action components

Action components are specific extensions of standard workflow action with additional business logic.

### Gateway exclusive 

Gateway exclusive contains a named collection of sub actions and conditionally executes the first one of them that satisfy action predicates and permissions. Gateway exclusive components can be nested in more than one level. Here are the gateway exclusive modifiers:

* actions - object type modifier, contains the named collection of workflow state action definitions where the first one that satisfy action predicates and permissions is applied. 

### Follow up

Follow up component supports the scenario when applying action requires some mandatory values to apply. If required data are not provided by client the server answers with http error 409 and includes metadata description what is required. Client can render generic screen using metadata description and send the required values in the next call. Here are the follow up modifiers:

* actions - object type modifier, contains the named collection of response workflow action definitions where each action defines additional response closure that returns metadata for the client that describes format of the missing required data. In runtime follow up component validates for all response actions followUp node contains sub object with respective action name. In case for some action data are missing the response action closure return value is returned to the client along with http status 409.


# Execution closures

Execution closures extend entity model and workflow model with executable code. Execution closures can be attached to various levels on entity model and workflow model depending on closure type and runtime execution logic. GDF3 framework runtime executes closures in specific moments when handling the client request.

Execution closures have the following modifiers:

* name - string value modifier, contains name of the closure that serves also as the identifier. 
* description - string value modifier, contains business description of the closure for documentation purposes.
* priority - integer value modifier, allows to configure the order of closure execution if closures are dependent on other closures where the smallest priority means the rule is executed as the first. Default value is 100.
* implementedInClass - string value modifier, contains groovy class name (with package) where is the execution closure source code implementation. Code for the closure in form of lambda function can be found in the class source file under the rule name/identifier in the groovy builder pattern.

## Rules

Rules are execution closures with the following specification:

* Rules do not return value
* Rules can change the entity data or load other entities and change their data. Properties marked as calculated in the entity model should be calculated in rules.
* Rules can throw a business exception to stop the business code execution.

## Validations

Validations are execution closures with the following specification:

* Validations do not return value
* Validations should not change the entity data but they can load other entities to implement more complex validations.
* Validations can throw a business exception to stop the business code execution.

## Predicates

Predicates are execution closures with the following specification:

* Predicates return boolean value true or false
* Predicates should not change the entity data but they can load other entities to implement more complex predicates.
* Predicates should not throw a business exception but instead should return the value false

## Execution closure types

Execution closure type determines when the closure is executed and where in the model it can be attached. At first there are entity model execution closure types that can be attached to any building block in the model:

* init.rules - initialize values when entity is created.
* input.validations - validate input data when entity is created or updated.
* input.rules - calculate or validate input data when entity is created or updated.
* delete.rules - if attached to the root level it is executed on entity deletion but if attached on any sub level it is executed when the sub level is deleted from the data.
* save.validations - validate entity data before saving to the database when entity is created or updated
* save.rules - calculate or validate entity data before saving to the database when entity is created or updated
* predicates - evaluated when used in dynamic permission configuration where access is allowed or denied based on data in the current entity or any other entities. Return value true means access is granted otherwise access is denied.


At second there are workflow model execution closure types:

* predicates - if predicates are defined on workflow action level then action is allowed when all its predicates returned true otherwise action is disabled. If predicates are defined on workflow top level then they can be used in dynamic permission configuration on workflow actions or workflow states.
* rules - can be defined only on workflow action level and are executed when action is applied

# Permission configuration

Permission configuration can be defined on both entity model and workflow model. If permission configuration is defined on entity model then entity data in all create od update operations are protected. If permission configuration is defined on workflow model then entity data in specific context of workflow root, workflow state or workflow actions are protected. 

Permissions can be of type read and write. Read permissions are evaluated before entity data are sent to client and all entity data properties where read permission is denied are deleted from the result. Write permissions are evaluated when entity is created or updated and client receives access denied exception if any of the entity data properties changed by client is denied by write permissions.

Permission configuration can have the following modifiers:

* objectProperties - list of string modifier, contains list of property paths where permission is applied.
* tokens - list of string modifier, contains list of permission tokens where access is granted if the user owns at least one token. Tokens can be static where ownership of token is derived from membership in user application roles or tokens can be dynamic where ownership of token is evaluated by predicate execution closure of the same name attached to entity model or workflow model.
* deny -  boolean flag modifier, if true the permission logic is reversed and access is denied instead of allowed. Default value is false.
* nodePermissions - list of string modifier, contains list of additional array or sub object permission types. This additional permission types grant permission to create, update or delete item in array or create, update or delete sub object data respectively.

# Controller information

Controller information contains metadata about entity which is accessible by JSON REST interface. Controller information contains the following modifiers:

* baseUrl - string value modifier, contains base relative REST url where entity is accessible.

TODO: add more controller information

# Database model information

Database model information contains reference to main physical database table. If entity model represents hierarchical structure the main database tables may have sub tables with name starting with main table name and adding the suffix name related to sub table content.

* collection - string value modifier, contains the main physical table name.

Information about sub tables is defined in subCollection modifier on the respective hierarchy level.

# GDF3 simple data type binding

This markdown table describes property data type binding for GDF3 framework. The meaning of columns is:

* data type - logical data type name with optional size understandable by non coders people like customer, analyst, consultant
* framework - technical data type used in GDF3 metadata json file for describing property type
* modifiers - the most important data type modifiers typically specifying data size for variable length data types
* database MS SQL - data type used for generating database model on MS SQL relational database server
* database PostgreSQL - data type used for generating database model on PostgreSQL relational database server
* Java - data type used in Java programming language in ORM mapper
* JSON schema - data type used in JSON schema files that describe REST WS API provided in swagger format
* UI widgets - Examples of UI widgets that can be used to display/edit the property value on UI screen
* description - short specification of data type in human text


| data type        | framework | modifiers           | database MS SQL | database PostgreSQL | database Oracle |      Java       |          JSON schema          |   UI widgets    | description                                                           |
| ---------------- | --------- | ------------------- | :-------------: | :-----------------: | :-------------: | :-------------: | :---------------------------: | :-------------: | --------------------------------------------------------------------- |
| string small     | string    | max length          |      char       |        char         |      char       |     String      |            string             |      text       | Short text string, typically up to 20 characters                      |
| string medium    | string    | max length          |     varchar     |       varchar       |     varchar     |     String      |            string             |      text       | Medium length single line text string, typically up to 400 characters |
| string large     | string    | max length          |  varchar(max)   |        text         |      clob       |     String      |            string             | multiline text  | Long text string, potentially very large                              |
| date             | date      |                     |      date       |        date         |      date       |    LocalDate    |   string (with format date)   |      Date       | A calendar date (year, month, day)                                    |
| datetime         | datetime  |                     |    datetime2    |      timestamp      |    timestamp    |  LocalDateTime  | string (with format datetime) |    DateTime     | A date and time without timezone information                          |
| time             | time      |                     |      time       |        time         |      date       |    LocalTime    |   string (with format time)   |      Time       | A time of day without date or timezone information                    |
| duration         | duration  |                     |      char       |        char         |      char       |    Duration     | string (with format duration) |    Duration     | A period of time in ISO 8601 duration format                          |
| boolean          | bool      |                     |       bit       |       boolean       |     number      |     Boolean     |            boolean            |    checkbox     | A true or false value                                                 |
| int 32 bit       | int32     |                     |       int       |         int         |     number      |     Integer     |            number             |     Number      | A 32-bit signed integer                                               |
| int 64 bit       | int64     |                     |     bigint      |       bigint        |     number      |      Long       |            number             |     Number      | A 64-bit signed integer                                               |
| decimal 128 bit  | decimal   | max size, precision |     decimal     |       numeric       |     number      |   BigDecimal    |            number             |     Number      | A fixed decimal point decimal number with 128-bit precision           |
| currency         | currency  |                     |     decimal     |       numeric       |     number      |   BigDecimal    |            number             |    Currency     | A monetary value with specific fixed decimal point precision          |
| float            | float     |                     |      float      |     real/float4     |      float      |      Float      |            number             |     Number      | A single-precision floating-point number                              |
| double           | double    |                     |     double      |  double precision   |      float      |     Double      |            number             |     Number      | A double-precision floating-point number                              |
| binary small     | binary    | max length          |     binary      |        bytea        |       raw       |     Binary      |  string (with base64 format)  | Image, Hex code | Small binary data, typically up to 100 bytes                          |
| binary   large   | binary    | max length          |    varbinary    |        bytea        |      blob       |     Binary      |  string (with base64 format)  | Image, Hex code | Large binary data, e.g., a large image or file                        |
| objectId         | objectId  |                     | uniqeidentifier |        uuid         |    varchar2     |    ObjectId     |   string (with format UUID)   |      text       | A global unique identifier generated by the system                    |
| string localized | string    | flag localized=true |      json       |        jsonb        |      clob       | LocalizedString |            object             | localized text  | A string that contains translations to multiple languages             |