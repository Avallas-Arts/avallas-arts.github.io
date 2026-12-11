[Home (Self-Assessment)](./) | [Code Review Video](./code-review) | [Enhancement 1: Software Design](./enhancement-1) | [Enhancement 2: Algorithms](./enhancement-2) | [Enhancement 3: Databases](./enhancement-3)

# Enhancement Three: Databases

## Artifact Links

- [View Enhanced Desktop Application Source Code (Python/Tkinter)](https://github.com/Avallas-Arts/avallas-arts.github.io/tree/main/artifacts/enhanced-desktop)
- [View Enhanced Mobile Application Source Code (Android/SQLite)](https://github.com/Avallas-Arts/avallas-arts.github.io/tree/main/artifacts/enhanced-mobile)
- [View Original CS-360 Android App Source Code](https://github.com/Avallas-Arts/avallas-arts.github.io/tree/main/artifacts/original-cs360)

## Database Architecture Diagram

![Database Architecture Diagram for SQLite and MongoDB](assets/DatabaseArchitecture.drawio.png)

*Figure 1: Side-by-side schema comparison of the upgraded Android SQLite inventory table and the desktop MongoDB inventory_items collection.*

---

# Narrative

## Artifact Description

The artifact I selected for my database enhancement is Avalla’s Inventory System, which began as an Android mobile application named “InventoryApp” created during CS-360: Mobile Architecture and Programming. The original application ran solely on Android using a local SQLite database, allowing users to register and log in, view an inventory grid, perform basic CRUD operations, and receive SMS alerts when an item’s quantity reached zero. For this capstone, I expanded that standalone mobile app into a cross-platform system by upgrading the Android SQLite schema and building a Python desktop companion backend with MongoDB Community Edition.

## Artifact Selection and Justification

I selected this artifact for the databases enhancement so I could expand a single-device mobile app into a cross-platform, offline-first inventory system for my small business, Avalla’s Arts. Connecting the original Android SQLite database to a new Python desktop backend powered by MongoDB Community Edition and the open-source PyMongo driver demonstrates my ability to design and maintain data consistency across two different database paradigms (MongoDB, Inc., 2026a; SQLite, 2026). A central part of that work involved reconciling structural differences between the two engines: SQLite uses “a more general dynamic type system” (SQLite, 2026, Section 1, para. 1) without dedicated Boolean or datetime column types, while MongoDB defaults to flexible, schema-less documents. Building a reliable bridge between them required explicit type mapping, validation, and state tracking on both sides.

To support offline edits without data collisions, I upgraded the Android database in `InventoryDatabaseHelper.java` to version 2 and mirrored its structure in `database_manager.py` on the desktop. I replaced reliance on local auto-incrementing integer keys with UUIDv4 `sync_id` strings, added UTC epoch millisecond `last_modified` timestamps for Last-Write-Wins conflict resolution, and introduced `is_deleted` tombstone flags alongside `is_dirty` tracking flags to queue offline changes safely. On the MongoDB side, I enforced a strict `$jsonSchema` collection validator and created a unique index on `sync_id`. Following MongoDB’s guidance that developers should “use schema validation to prevent unintended schema changes and data type errors” (MongoDB, Inc., 2026b, para. 2) and that “a unique index ensures that the indexed fields do not store duplicate values” (MongoDB, Inc., 2026c, para. 1), the backend automatically rejects malformed writes and duplicate records. I also upgraded security across both databases by replacing plain-text password storage with salted `bcrypt` hashing on desktop and salted SHA-256 hashing on Android, using parameterized SQLite queries in line with OWASP’s principle that “input validation complements parameter binding; it does not replace it” (OWASP, 2026, Input Validation section). Finally, I built `auth_security.py` with PyJWT to authenticate sync requests using JSON Web Tokens (JWT), which RFC 7519 defines as “a compact, URL-safe means of representing claims to be transferred between two parties” (Jones et al., 2015, Abstract), paired with environment-variable configuration (`os.getenv`) and Python’s secrets module for cryptographically strong fallback keys (Python Software Foundation, 2026a). To confirm these controls work as intended, I wrote automated unittest suites (`test_database.py` and `test_auth_security.py`) that verify `$jsonSchema` write rejection, soft-delete tombstones, dirty flag tracking, password hashing, and token tampering and expiration checks.

## Course Outcome Alignment

The database enhancements completed for this artifact meet the course outcomes I targeted in my Module One plan. I met Outcome 3 (designing and evaluating computing solutions while managing trade-offs) by bridging the structural differences between a relational Android SQLite database and a document-based MongoDB backend. Standardizing UUIDv4 `sync_id` values, UTC epoch millisecond timestamps, and a MongoDB `$jsonSchema` validator ensured consistent data translation between the two schemas despite their different type systems. I met Outcome 4 (using well-founded and innovative techniques, skills, and tools) by building an offline-first persistence layer with open-source and source-available tools (SQLite, MongoDB Community Edition, PyMongo, and Python’s standard library) and validating each database requirement with automated unittest suites (`test_database.py` and `test_auth_security.py`). These tests support repeatable, independent test runs (Python Software Foundation, 2026b). 

I met Outcome 5 (developing a security mindset) by addressing vulnerabilities across both database layers and the sync authentication boundary. On desktop, I replaced plain-text credential storage with salted `bcrypt` hashing in `database_manager.py`, and on Android I added salted SHA-256 hashing and parameterized SQLite queries in `InventoryDatabaseHelper.java`. I also secured sync requests with two-hour expiring JWTs in `auth_security.py` and, during final project cleanup, removed the initial hardcoded signing secret key in favor of environment-variable configuration (`os.getenv`) with a `secrets.token_hex(32)` fallback. Outcomes 1 and 2 are covered across this artifact’s contextual in-code comments, database architecture documentation, and the companion desktop UI and algorithm enhancements. This brings all five course outcomes to completion for my ePortfolio for this enhancement.

## Reflection

Enhancing this artifact gave me practical experience with distributed data management, offline consistency, and authentication security. Working across both SQLite and MongoDB showed me that while a NoSQL database offers flexible document storage, pairing it with a relational mobile database still requires strict developer-enforced validation and indexing to keep records consistent. Incorporating instructor feedback from Module One directly shaped this design, particularly the recommendation to account for how SQLite and MongoDB stay consistent when one system is offline while demonstrating practical value for Avalla’s Inventory System.

The biggest challenge I faced was handling offline edits and deletions reliably across two independent devices. Hard-deleting rows on one platform would cause missing record discrepancies during sync, since the other device would have no record that a deletion occurred. Implementing soft-delete tombstones (`is_deleted`) and offline change tracking (`is_dirty`) solved that problem by letting the UI hide deleted records while preserving the deletion flag for reconciliation. Comparing timestamps across devices also required eliminating local time zone mismatches by storing every `last_modified` value in UTC epoch milliseconds on both Android and Python. Finally, building and later updating `auth_security.py` reinforced how stateless JWT verification protects local endpoints without extra database lookups, and why moving secrets out of source code into environment variables is essential before publishing any repository publicly.

## References

Jones, M., Bradley, J., & Sakimura, N. (2015). *JSON Web Token (JWT) (RFC 7519)*. Internet Engineering Task Force. <https://datatracker.ietf.org/doc/html/rfc7519>

MongoDB, Inc. (2026a). *PyMongo documentation.* <https://pymongo.readthedocs.io/>

MongoDB, Inc. (2026b). *Schema validation.* MongoDB Database Manual. <https://www.mongodb.com/docs/manual/core/schema-validation/>

MongoDB, Inc. (2026c). *Unique indexes and duplicate values.* MongoDB Database Manual. <https://www.mongodb.com/docs/manual/core/index-unique/>

OWASP. (2026). *SQL injection prevention cheat sheet.* OWASP Cheat Sheet Series. <https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html>

Python Software Foundation. (2026a). *secrets: Generate secure random numbers for managing secrets.* Python 3 Documentation. <https://docs.python.org/3/library/secrets.html>

Python Software Foundation. (2026b). *unittest: Unit testing framework.* Python 3 Documentation. <https://docs.python.org/3/library/unittest.html>

SQLite. (2026). *Datatypes in SQLite.* <https://www.sqlite.org/datatype3.html>
