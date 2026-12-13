# Common Challenges in Testing Enterprise Application Web Services


## Introduction

Testing enterprise application using automated integration tests is a challenge that combines knowledge from software engineering, system architecture and business expertise in the field. Unlike simple unit tests, enterprise service tests must deal with complex data models, data dependencies, real world data complexity, multi-layered security, stateful business processes, distributed infrastructure and dependencies to external applications.  Integration tests compared to unit tests are slower as they are testing the full stack, they have to solve the reproducibility problem as they maintain state in the database and they have to implement in some scenarios the data anonymization procedures. But despite all these challenges and additional costs we think integration tests are inevitable part of testing process prior to deploying the enterprise application to customer environment.

---

## Dimensions of the problem

Each dimension in our case represents the separate sub problem that requires specific handling of test inputs where meaningful test has to combine all the dimensions according to defined business rules.   

---

### 1. Authentication and Authorization Dimension

Enterprise applications enforce sophisticated security models: role-based access control (RBAC), multi-tenancy, service accounts, user defined roles, row level access. Automated tests must combine all of these security models correctly to exercise the application under all possible or at least all realistic security scenarios.


### 2. Business Process State Dimension

Testing these workflows is inherently sequential: to test a transition from state C, the test must first drive the entity through states A and B. This creates long, fragile setup chains where a failure in any early step cascades into failures in all subsequent assertions. Negative path testing — verifying that invalid transitions are correctly rejected — requires equal coverage to happy paths but is often neglected. Concurrent workflow transitions introduce race conditions that are nearly impossible to reproduce deterministically. Business rules embedded in transitions (such as "a project cannot be closed while it has open tasks") require complex preconditions that must be carefully orchestrated in test setup.

---

### 3. Business Data 

Each combination of current user and workflow state determines the subset of business data that can be changed by the current user and workflow state. Usually this combination also overrides what data are optional and what are required. In addition the data subset is limited by other business rules that are not declarative. 

---

### 4. Data Value Domains

- basic data type and schema declarative rules
- referential integrity
- non declarative business rules
- real values vs edge values generators

Enterprise data models are deeply relational. Creating a task requires a project; a project requires a company and a line of business; a company requires organizational units. This dependency graph means that test setup must resolve references in the correct order, and every referenced entity must exist before the entity that depends on it can be created.

A common pattern is to use the application's own query API (such as RQL — Resource Query Language) to locate existing reference entities before creating new ones. This is elegant in theory but introduces its own fragility: if the RQL query returns no results because the snapshot does not contain the expected data, the test fails with a misleading error. If the query returns multiple results, the test may pick the wrong entity. Reference resolution order is critical — creating entities in the wrong sequence causes foreign key violations that are difficult to diagnose from HTTP error responses alone.


## Technical Implementation Preconditions

The proposed approach in basically an approach. It requires some technical implementation but it is not too tightly sticked with it. In our case we used JUnit testing framework as it is the most common in Java ecosystem and we tested application created in Java Spring Boot library. We expect the selected implementation will provide the following features:

1. Fast DB Snapshot save/load/compare - solves the reproducibility problem. If the data are always loaded prior to test execution then the test code can freely modify data on its own. There are several ways how to create the snapshots like construction tests, migration procedure or mixing data sources. This approach requires full stack running on local machines but this is solvable by docker containers.
2. Simple user and app context switch - modern enterprise application use OAuth2 authentication. The library must smoothly switch the user and application contexts with one liner and keep/maintain the user tokens on the background. The test code should always use role names and the test library will choose one of the user belonging to one of the roles. Roles can be static coming from IAM or in more complex scenarios they can be calculated by application configuration. Each project must implement specific role members functions.
3. Test templates by scenario. The approach expects some specific test scenarios and for each scenario there should be created some template or the pattern test. AI will then try to copy this template for specific scenarios like construction, bug simulation, false/positive or security tests.


## JAQ Tools Concepts



### Metadata

The JAQ tooling is based on metadata collected from the application. Here metadata definition is important how they are used in our context.

Metadata are both business and technical information extracted from the application in order to simplify AI tasks by using smaller and right sized context. Metadata are verified and authorized by human expert.

Metadata can be extracted either from static source code analysis which is straightforward approach or they can be extracted from application runtime if application supports it by specific metadata services.

Basic idea is not to always analyse tons of source code again and again but to collect relevant information that describes the application behaviour in some simpler technical format (json, yaml, ... ).

Example of standardized runtime metadata is OpenAPI definition provided by many application frameworks e.g. by Spring.

Metadata can contain the following information

* API description
* Process description
* Entity model description including dependencies/relations
* Security description
* Business rule description

### Basic test templates

Now let's describe the basic test templates what JAQ tool will provide out of the box without specific prompting. All the scenarios will use metadata knowledge in order to create the integration tests.

* Construction tests with synthetic data - create the synthetic data in as many variations as we can find in real world. In construction tests we combine process, security and entity model metadata to generate synthetic data. The synthetic data must follow the business rules. The last step of construction test is creation of snapshot file.
* Construction tests with migration data - in many cases there exists sample or migration data provided by customer. This variation of construction test will follow basically the same algorithm but it will use the combination of real data stored in some form of dataset.
* Bug simulation tests - simulate the bug from the issue description coming from external source by lookup in the data created by construction test and applying the operation described in issue.
* False/positive tests - Test all options that are not allowed by process, business rule or entity model definition and assert if operation is successful. The data will be looked up in data created by construction test.
* Security tests - These are specific false/positive tests with focus on security validation. The data will be looked up in data created by construction test and all security configurations will be tested.
* Scenario tests - will create test for more complex scenarios by given text description of test scenario where user can combine basic building blocks provided by JAQ tool. Example can be like create entity of type E and proceed using business process P to state S1 and set property A to value VA and property B to value VB. When in state S2 create 2 entities F and proceed both of them to state S3.

### Applying new feature

The standard development lifecycle is mostly about applying changes and testing them efficiently in the following steps:

1. The new branch will be created for the new change.
2. Change will be interpreted by AI and whatever is easier will be applied on the feature branch:
    - metadata will be directly changed or
    - application will be refactored and metadata will be refreshed. Here the feature implementation does not to be finished just the API or process must be changed in order to refresh metadata.
3. Test for testing the new feature will be created. Due to the possible complexity of new feature the test will be probably implemented as scenario test where scenario will be created from new feature description. The choice will depend on the difficulty of the new feature. 
4. Test can be executed on the original application and should fail.
5. The new feature will be implemented fully in the application on the feature branch including the DB model and data update. 
6. The new feature will be approved by the successful feature test
7. All relevant existing tests will be refactored by metadata to be compatible with the new feature.



---
