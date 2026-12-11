[Home (Self-Assessment)](./) | [Code Review Video](./code-review) | [Enhancement 1: Software Design](./enhancement-1) | [Enhancement 2: Algorithms](./enhancement-2) | [Enhancement 3: Databases](./enhancement-3)

# Enhancement Two: Algorithms and Data Structures

## Artifact Links

- [View Enhanced Desktop Application Source Code (Python/Tkinter)](https://github.com/Avallas-Arts/avallas-arts.github.io/tree/main/artifacts/enhanced-desktop)
- [View Enhanced Mobile Application Source Code (Android/SQLite)](https://github.com/Avallas-Arts/avallas-arts.github.io/tree/main/artifacts/enhanced-mobile)
- [View Original CS-360 Android App Source Code](https://github.com/Avallas-Arts/avallas-arts.github.io/tree/main/artifacts/original-cs360)

## Algorithm Design and Live Sync Screenshots

![Module One Sync Pseudocode](assets/Pseudocode.png)

*Figure 1: Initial Module One pseudocode outlining the hash-map lookup and timestamp comparison design before expanding to full bidirectional sync with soft-delete tombstones.*

![Before Sync: Desktop and Android Inventory State](assets/BeforeSync.png)

*Figure 2: Offline desktop and Android inventory states before running the local HTTP sync bridge.*

![After Sync: Converged Desktop and Android Inventory State](assets/AfterSync.png)

*Figure 3: Converged desktop and Android inventory states after running bidirectional sync over the local sync bridge.*

---

# Narrative

## Artifact Description

The artifact I selected for my algorithms and data structures enhancement is Avalla’s Inventory System, which began as an Android mobile application named “InventoryApp” created during CS-360: Mobile Architecture and Programming. The original application ran solely on Android using a local SQLite database, allowing users to register and log in, view an inventory grid, perform basic CRUD operations, and receive SMS alerts when an item’s quantity reached zero. For this enhancement, I engineered an offline-first sync engine (`sync_engine.py`), a local threaded HTTP sync bridge (`sync_server.py`), and an Android sync client (`SyncManager.java`) to reconcile inventory data reliably between the mobile SQLite database and the desktop MongoDB backend. 

## Artifact Selection and Justification

I selected this artifact for the algorithms and data structures enhancement so I could solve a real distributed-systems problem for my small business, Avalla’s Arts, which was reconciling two databases that are edited independently offline. A basic sync routine that compares every mobile record against every desktop record using nested loops would run in quadratic O(N * M) time and slow down dramatically as inventory grows. To solve this efficiently, I built `sync_engine.py` to load desktop records into a Python hash map (dictionary) keyed by each item’s UUIDv4 `sync_id` for O(1) average lookups while tracking processed identifiers in a hash set (`seen_sync_ids`). This reduces the entire two-way reconciliation pass to linear O(N + M) time and O(N + M) space complexity.

I further improved the artifact with deterministic Last-Write-Wins (LWW) conflict resolution and strict data-integrity safeguards. When both devices modify the same record offline, `SyncEngine` compares UTC epoch millisecond timestamps (`last_modified`) so the newer edit wins. To resolve exact timestamp ties, the algorithm applies a two-tier tiebreaker: soft-delete tombstones override active edits so deleted items don’t become “zombie” records, and the desktop hub acts as the final authority when both records remain active. The engine also skips identical records for idempotency, clears `is_dirty` flags after reconciliation to prevent infinite sync loops, and runs fail-fast batch validation before affecting any database state. This includes rejecting Python booleans masquerading as integers, which follows OWASP’s guidance to “reject invalid requests with a clear error; do not continue with partially validated data” (OWASP, 2026, Validate Structured Data section). To verify these edge cases without affecting live data, I use dependency injection to build an automated unittest suite (`test_sync_engine.py`) with an in-memory mock database, with all nine test cases passing (Python Software Foundation, 2026b).

To connect this algorithm across both platforms without relying on proprietary third-party SDKs, I built a localhost-only `ThreadingHTTPServer` sync bridge (`sync_server.py`) using Python’s standard library (Python Software Foundation, 2026a). This is protected by JWT Bearer authentication and a 1 MB payload cap, matching OWASP’s recommendation to “apply request size limits before buffering or parsing input” (OWASP, 2026, Parse Safely, Then Validate section). On Android, I implemented `SyncManager.java` using `HttpURLConnection`, which provides “a URLConnection with support for HTTP-specific features” (Android Developers, 2026b), paired with SQLite transaction helpers in `InventoryDatabaseHelper.java`. By using port 5000 through Android Debug Bridge (`adb reverse tcp:5000 tcp:5000`) to 127.0.0.1:5000 (Android Developers, 2026a), I verified full bidirectional inserts, quantity updates, and soft-delete tombstone propagation live between the Android emulator and desktop Tkinter dashboard.

## Course Outcome Alignment

The algorithms and data structures enhancements completed for this artifact meet the course outcomes I targeted in my Module One plan. I met Outcome 3 (designing and evaluating computing solutions while managing trade-offs) by replacing quadratic O(N * M) comparisons with linear O(N + M) hash-map reconciliation and making deliberate distributed-systems trade-offs such as favoring deterministic LWW conflict resolution and tombstone priority over manual merge prompts. This keeps inventory workflows fast and predictable for small businesses such as my own. I met Outcome 4 (using well-founded and innovative techniques, skills, and tools) by decoupling `SyncEngine` from MongoDB through dependency injection for isolated unit testing, running Python’s `ThreadingHTTPServer` on a background daemon thread so network requests never freeze the Tkinter event loop. I also resolved emulator routing issues with adb reverse using only standard library and open-source tools. I reinforced Outcome 5 (developing a security mindset) across the sync layer by enforcing fail-fast schema validation on incoming JSON batches, limiting HTTP payloads to 1 MB before parsing, returning generic login errors to prevent username enumeration, validating JWT signatures and expiration before sending payloads to `SyncEngine`, and binding the local bridge to 127.0.0.1. Finally, I supported Outcomes 1 and 2 (collaboration and professional communication) through PEP 8 conventions, contextual inline comments explaining code functionality, and clear documentation of how live end-to-end sync was fixed and verified (van Rossum et al., 2001). Since this is the final enhancement, all five Course Outcomes have been fully met for my ePortfolio final project submission. 

## Reflection

Developing this enhancement changed how I think about software reliability. Designing `SyncEngine` with dependency injection showed me the value of isolating algorithmic logic from live infrastructure. Relying on a small database interface let me test exact millisecond ties, tombstone collisions, and malformed batches without risking damage or corruption to my live MongoDB database. Incorporating instructor feedback from Module One also shaped this work directly, particularly the recommendation to expand my sync logic to handle efficient record lookups, conflicting updates, and missing records. Along the way, I also gained a stronger appreciation for defensive programming in dynamically typed languages, including explicitly rejecting Booleans when validating integer quantities and using safe dictionary lookups to prevent `KeyError` crashes.

Several debugging challenges also improved my troubleshooting and security habits. First, while wiring `sync_server.py` into `SecurityManager`, I caught a critical logic flaw where `verify_sync_token()` returned a dictionary containing `“success”: False` for invalid or expired tokens. Since a non-empty dictionary evaluates as true in Python, a basic “if not” check would have bypassed the JWT validation I set up. Explicitly checking `token_result.get(“success”)` ensured this critical flaw was addressed. While writing code, I ran into a few minor indentation errors that resulted in unnecessary time spent trying to debug what I thought was a larger issue. This reminded me of the importance of keeping track of indentation and managing scope in Python to ensure functions are not nested incorrectly. Finally, during live cross-platform testing between the desktop bridge and the Android emulator, the desktop bridge was successful while the Android `SyncManager.java` hit a `SocketTimeoutException` against 10.0.2.2:5000, the emulator's documented host loopback alias (Android Developers, 2026c). Updating `SyncManager.java` to display the exact Java exception helped me isolate the problem to the virtual NAT router rather than my code. Following Android’s documentation that states “adb has a reverse command that can forward requests on a specific port on the device to a different port on the host machine” (Android Developers, 2026a, Set up reverse port forwarding with ADB section), I ran `adb reverse tcp:5000 tcp:5000`, updated SyncManager to target the new 127.0.0.1:5000 with a 15-second timeout, and verified that the live sync was working on both ends. 

## References

Android Developers. (2026a). *Access a local development server from WebView.* <https://developer.android.com/develop/ui/views/layout/webapps/access-local-server>

Android Developers. (2026b). *HttpURLConnection.* <https://developer.android.com/reference/java/net/HttpURLConnection.html>

Android Developers. (2026c). *Network address space.* <https://developer.android.com/studio/run/emulator-networking-address>

OWASP. (2026). *Input validation cheat sheet.* OWASP Cheat Sheet Series. <https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html>

Python Software Foundation. (2026a). *http.server: HTTP servers.* Python 3 Documentation. <https://docs.python.org/3/library/http.server.html>

Python Software Foundation. (2026b). *unittest: Unit testing framework.* Python 3 Documentation. <https://docs.python.org/3/library/unittest.html>

van Rossum, G., Warsaw, B., & Coghlan, N. (2001). *PEP 8: Style guide for Python code.* Python Software Foundation. <https://peps.python.org/pep-0008/>
