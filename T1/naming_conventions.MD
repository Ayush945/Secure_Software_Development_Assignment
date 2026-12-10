# Coursework Task 1 Instructions

The Data Flow Diagram (DFD), the misuse case diagram and the Python code describe the same system, so they must use the same names. Every actor, data store, process and data flow on the DFD has an identifier in the `tm.` style, and that identifier is used to link the element to the Python code and the misuse case diagram. These conventions are checked during marking.

The examples below shows a library system, in which a member borrows a book.

## Naming convention high level summary
 
| Element | Name on the DFD | Python code | Misuse case diagram |
|---|---|---|---|
| Actor | `Member` | `class Member: """tm.Actor.Member"""` | `actor "Member" as tm_Actor_Member` |
| Data store | `Books` | `class Book: """tm.Store.Books"""` | Not used |
| Process | `Loans` | `def borrow_book(): """tm.Process.Loans"""` | Not used |
| Data flow | `borrow_request` | `def borrow_book(): """tm.Flow.borrow_request"""` | `usecase "Borrow a book" as tm_Flow_borrow_request` |
 
A function that carries out several elements lists all their identifiers in one docstring, one per line, as shown in [Python code](#python-code).

## Identifiers

Each actor, data store, process and data flow on the DFD has an identifier of the form `tm.<Type>.<Name>`. The type words are the element types Threat Dragon itself uses.

| DFD element | Type | Example name on the DFD | Identifier |
|---|---|---|---|
| Actor | `Actor` | Member | `tm.Actor.Member` |
| Data store | `Store` | Books | `tm.Store.Books` |
| Process | `Process` | Loans | `tm.Process.Loans` |
| Data flow | `Flow` | borrow_request | `tm.Flow.borrow_request` |

- `<Name>` is the name exactly as it is written on the DFD.
- Names of actors, data stores, processes and data flows use only letters, digits and underscores, with `_` in place of spaces, for example `borrow_request`.
- Capitalization is ignored when identifiers are compared, so `tm.Flow.borrow_request` and `tm.flow.Borrow_Request` are the same.

## Python code

Identifiers are written in docstrings, with one identifier per line, at the start of the docstring.

- An actor or data store is tagged on the class that represents it.
- A process or data flow is tagged on the function that carries it out, usually a route function. A function that handles several flows lists each one.
- Every element on the DFD, apart from trust boundaries, must be tagged somewhere in the code, and every identifier in the code must match an element on the DFD.

```python
class Member:
    """tm.Actor.Member"""


class Book:
    """tm.Store.Books"""


@app.post("/loans")
def borrow_book():
    """tm.Process.Loans
    tm.Flow.borrow_request
    tm.Flow.book_lookup
    tm.Flow.book_record
    tm.Flow.loan_confirmation
    """
```

## Threat Dragon DFD

Elements on the DFD are named with underscores instead of spaces, such as `borrow_request`. The identifier is formed from the element type and this name, so `tm.` is not written on the DFD itself.

```json
[
  { "shape": "actor",   "data": { "type": "tm.Actor",   "name": "Member" } },
  { "shape": "process", "data": { "type": "tm.Process", "name": "Loans" } },
  { "shape": "store",   "data": { "type": "tm.Store",   "name": "Books" } },
  { "shape": "flow",    "data": { "type": "tm.Flow",    "name": "borrow_request" } }
]
```

## Misuse case diagram
 
The misuse case diagram uses identifiers as PlantUML aliases, with the dots replaced by `_`. The label shown on the diagram stays a readable name.
 
- Each actor that is not a misuser uses its own identifier, for example `tm_Actor_Member`.
- Each regular use case uses the identifier of the DFD data flow that starts it, usually the actor's request, for example `tm_Flow_borrow_request`. Aliases must be unique, so each data flow starts at most one use case.
- Misusers, misuse cases and mitigations need no identifier.
In the library example, a member borrows books as normal, while a malicious member borrows every copy of a book so that no one else can. A limit on loans per member mitigates this.
 
```plantuml
@startuml
left to right direction
 
actor "Member" as tm_Actor_Member
actor "Malicious member" as MaliciousMember <<misuser>>
 
rectangle "Library System" {
  usecase "Borrow a book" as tm_Flow_borrow_request <<regularUse>>
  usecase "Borrow every copy" as BorrowEveryCopy <<misuse>>
  usecase "Limit loans per member" as LimitLoans <<mitigation>>
}
 
tm_Actor_Member --> tm_Flow_borrow_request
MaliciousMember --> BorrowEveryCopy
BorrowEveryCopy ..> tm_Flow_borrow_request : <<threatens>>
LimitLoans ..> BorrowEveryCopy : <<mitigates>>
tm_Flow_borrow_request ..> LimitLoans : <<include>>
@enduml
```
