# RQL specification

RQL is an abbreviation for resource query language. RQL can be added to base REST get url to filter, sort, limit, count, transform the entities returned by base url. When filtering data RQL allows to define complex where condition similar to SQL query with all standard query operators and with possible complex and/or hierarchy.

The main advantage of RQL syntax compared to static controller parameters used e.g. in Spring framework is flexibility. There is much less need to create specific search controller methods because RQL syntax is generic and powerful enough to cover all standard query requirements.

Simple example: 

* Provided the base url is: pm/task/ 
* RQL is added to the base url by pattern: pm/task/?{rqlQuery}
* Example of real RQL is:  pm/task/?in(project,(MUM,PVZP,UPM2_uw360,UPM2_uw360_Central))&select(selection,docId,name,state,action,priority,milestone,epic,project,startDate,dueDate,solver,taskType,createdBy,created,ranking,relatedTasks)&sort(-dueDate,+solver)&limit(15)

## Standard operators

eq($property,$value) - Filters for objects where the specified property's value is equal to the provided value

ne($property,$value) - Filters for objects where the specified property's value is not equal to the provided value

lt($property,$value) - Filters for objects where the specified property's value is less than the provided value

gt($property,$value) - Filters for objects where the specified property's value is greater than the provided value

le($property,$value) - Filters for objects where the specified property's value is less than or equal to the provided value

ge($property,$value) - Filters for objects where the specified property's value is greater than or equal to the provided value

like($property,$value) - Filters for objects where the specified property's value matches specified pattern. 
This operator if used standalone may be forbidden for large tables as it does not use indexes.

rlike($property,$regular expression) - Filters for objects where the specified property's value matches specified (regex)pattern. 
This operator if used standalone may be forbidden for large tables as it does not use indexes.

contains($property,$value) - Filters for objects where the given field contains the specified value. 
This operator if used standalone may be forbidden for large tables as it does not use indexes.

startsWith($property,$pattern) - Filters for objects where the specified property's value matches specified pattern from the beginning
This operator can be provided on large tables as it uses efficient index search.

exists($property,$bool?) - Filters for objects where the specified property's exists ( is not null )

size($property,$size) - Filters for objects where the specified array property's has provided size

in($property,$array-of-values|$value) - Filters for objects where the specified property's value is in the provided array

nin($property,$array-of-values|$value) - Filters for objects where the specified property's value is not in the provided array

and($query,$query,...) - Applies all the given queries

or($query,$query,...) - The union of the given queries

not($rql) = negation

select($property,$property,...) - Trims each object down to the set of properties defined in the arguments

limit($maxCount,$start?) - Returns the given range of objects from the result set

first() - Returns the first record of the query's result set

one() - Returns the first and only record of the query's result set, or produces an error if the query's result set has more or less than one record in it.

sort($+|-$property,...) - Sorts by the given property in order specified by the prefix (+ for ascending, - for descending)

count($name?) - Returns the count of the number of records in the query's result set

sum($property,$name?) - Finds the sum of every value in the array or if the property argument is provided, returns the sum of the value of property for every object in the array

max($property?,$name?) - Finds the maximum of every value in the array or if the property argument is provided, returns the maximum of the value of property for every object in the array

min($property?,$name?) - Finds the minimum of every value in the array or if the property argument is provided, returns the minimum of the value of property for every object in the array

elemMatch($property,$condition) - Filters for objects where the specified array property's value matches $condition // elemMatch(documentReferences,eq(businessCode,BD75))

## Examples

Simple operator usage on single field

    price=10
    price=lt=10
    lt(price,10)
    price$=10 // can be $  $= = $

Logical operators

    price=10&startsWith(name,'cat')
    and(price=10,startsWith(name,'cat'))
    or(price=10,startsWith(name,'cat'))

Important note about operator | :

W3C org defined character '|' as special character that must be escaped in url which slightly broke original rql syntax. 
That is why this rql syntax price=10|startsWith(name,'cat') is NOT valid anymore. It means using simple queries with operator &
is allowed and it is compatible with the common rql parameter syntax. But for anything more complex the bracket syntax with or operator is the only option, e.g. :

    and(price=10,or(startsWith(name,'dog'),startsWith(name,'cat'))

More complex example: 

    in(project,(MUM,PVZP,UPM2_uw360,UPM2_uw360_Central))&in(state,(initial,inProgress,completed))&select(selection,docId,name,state,action,priority,milestone,epic,project,startDate,dueDate,solver,taskType,createdBy,created,ranking,relatedTasks)&sort(-dueDate,+solver)&limit(15)

## Framework extension functions

currentUser() - Returns current user id

now() - current datetime

toDate(dateTimeValue,pattern) - Date and time manipulation. Parameter dateTimeValue is in ISO8601 format with UTC timezone (ends with Z like yyyy-MM-ddTHH:mm:ss.SSSZ) or in local timezone of current user (no zone is specified like yyyy-MM-ddTHH:mm:ss.SSS). Parameter pattern has the following syntax (not ISO like):

    yyyy/MM/dd[ HH:mm:ss.[SSS]]

Each date and time part (like year or hour) can have the following values:

* \_ - represents original value from input parameter dateTimeValue.
* value - represents constant value like 2014 for year
* +value - adds value to original value from input parameter dateTimeValue.
* -value - subtracts value from original value from input parameter dateTimeValue.  

Examples for toDate:

        eq(lastUpdatedOn,toDate(now(),_/_/_)) - compares lastUpdatedOn with current day (records changed today)
        gt(lastUpdatedOn,toDate(now(),_/_/_ -1:_:_)) - returns records changed in last hour
        lt(dueDate,toDate(now(),_/_/+3)) - returns records (tasks) due in 3 days.
        lt(created,toDate(now(),_/_/1 0:0:0))&gte(created,toDate(now(),_/-1/1 0:0:0)) - returns records created in last month
        gt(lastUpdatedOn,toDate(now(),_/-3/+10 0:0:0.0))  - returns entities changed 3 months ago plus 10 days

