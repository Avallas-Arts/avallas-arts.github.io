[Home (Self-Assessment)](./) | [Code Review Video](./code-review) | [Enhancement 1: Software Design](./enhancement-1) | [Enhancement 2: Algorithms](./enhancement-2) | [Enhancement 3: Databases](./enhancement-3)

# Enhancement One: Software Design and Engineering

## Artifact Links

- [View Enhanced Desktop Application Source Code (Python/Tkinter)](https://github.com/Avallas-Arts/avallas-arts.github.io/tree/main/artifacts/enhanced-desktop)
- [View Enhanced Mobile Application Source Code (Android/SQLite)](https://github.com/Avallas-Arts/avallas-arts.github.io/tree/main/artifacts/enhanced-mobile)
- [View Original CS-360 Android App Source Code](https://github.com/Avallas-Arts/avallas-arts.github.io/tree/main/artifacts/original-cs360)

## System Architecture Diagram

![Architecture image.](assets/Architecture.drawio.jpg)

*Figure 1: Architecture connecting the Python/Tkinter desktop companion application and the Android mobile application through the local HTTP sync bridge.*

---

# Narrative

## Artifact Description

The artifact I selected for my software design and engineering enhancement is Avalla’s Inventory System, which began as an Android mobile application named “InventoryApp” created during CS-360: Mobile Architecture and Programming. The original application ran solely on Android using a local SQLite database, allowing users to register and log in, view an inventory grid, perform basic CRUD operations, and receive SMS alerts when an item's quantity reached zero. For this enhancement, I extended that standalone mobile app into a cross-platform solution by building a modular Windows desktop companion application in Python.

## Artifact Selection and Justification

I selected this artifact for the software design and engineering enhancement so I could port a single-platform Java Android application into a Windows desktop companion app in Python for my small business, Avalla’s Arts. Rather than placing all interface and database logic into one massive script, I built a modular architecture using Python’s built-in tkinter and ttk libraries, which provide “the standard Python interface to the Tcl/Tk GUI toolkit” (Python Software Foundation, 2026, para. 1). This structure separates responsibilities cleanly across four dedicated UI modules: `main_app.py`, `login_view.py`, `dashboard_view.py`, and `item_dialogs.py`. 

I improved the artifact through several core software engineering practices. In `main_app.py`, I built a single-window controller with frame switching to destroy inactive views cleanly and prevent stale UI states between sessions. I paired this with dependency injection to initialize the database, security, and sync services once at startup with a MongoDB ping check and a `WM_DELETE_WINDOW` shutdown hook. In `dashboard_view.py`, I adapted the mobile inventory grid into a searchable Treeview table with client-side cached filtering, hidden UUIDv4 `sync_id` row indexing for fast lookups, visual out-of-stock highlighting for zero-quantity items, and a thread-safe `after()` callback to refresh the grid automatically after background syncs complete. For data entry, I built reusable modal dialogs in `item_dialogs.py` and updated `AddItemActivity.java` on Android to validate both whole-number format and non-negative values before database calls, following OWASP’s guidance to “validate both syntax (the expected type and format) and semantics (whether the value makes sense for the operation)” (OWASP, 2026b, Input Validation Strategies section). Finally, `login_view.py` reinforces authentication security with password masking, automatic clearing of sensitive inputs and tokens on failed logins or logout, and generic login error messages. Following OWASP’s guidance, returning the same generic error whether a username or password is wrong removes response differences “to prevent the creation of a discrepancy factor, [which allows] an attacker to mount a user enumeration action against the application” (OWASP, 2026a, Authentication Responses section). 

## Course Outcome Alignment

The software design and engineering enhancements completed for this artifact meet the course outcomes I targeted in my Module One plan. I met Outcome 1 (building collaborative environments) by creating a Windows desktop companion application alongside the existing Android app so inventory can be managed across platforms to support a diverse user group. This is supported by contextual in-code comments that make the codebase readable for other developers. I met Outcome 2 (delivering professional-quality communications) by following PEP 8 style guidelines, including using single leading underscores as a “weak ‘internal use’ indicator” to distinguish internal helper methods from public interfaces (van Rossum et al., 2001, Descriptive: Naming Styles section). I also used clear docstrings tailored to a technical audience. I met Outcome 3 (designing and evaluating solutions while managing trade-offs) by translating the original Android Java functionality into Python on Windows and adapting features to fit desktop workflows, such as replacing mobile SMS zero-stock alerts with visual row highlighting in the Treeview grid. I met Outcome 4 (using well-founded and innovative techniques, skills, and tools) by applying a modular architecture, dependency injection, reusable modal dialogs, and thread-safe UI callbacks (`after()`) using Python’s open-source standard library to create a practical inventory tool. Finally, I reinforced Outcome 5 (developing a security mindset) at the interface layer with password masking, minimum password length checks, generic login errors, and UI-level input validation that pairs with the MongoDB `$jsonSchema` enforcement. This reflects the OWASP guidance that “client-side validation is bypassable; use it for immediate feedback” (OWASP, 2026b, Common Pitfalls section). This continues the coverage of all five course outcomes across my enhancements.

## Reflection

Enhancing this artifact strengthened my practical understanding of modular architecture, defensive programming, and cross-platform UI trade-offs. Separating the desktop application into a central controller, dedicated views, and reusable modal dialogs showed me how much easier it is to test, debug, and extend software when UI code never contains raw database queries. Incorporating instructor feedback from Module One also helped keep the design grounded. Showing how the desktop dashboard supports daily inventory tracking for Avalla's Arts gave the interface a clear real-world purpose while keeping the focus on core software engineering principles.

Several challenges came up during testing and improved my development habits. When testing offline startup with the MongoDB service stopped, the application initially hung on a blank window due to PyMongo’s default timeout, and destroying the root window on failure triggered a Tkinter `TclError`. I resolved both issues by setting a 3-second server selection timeout, running an immediate MongoDB ping check at startup, and tracking initialization with an `is_ready` flag before entering `mainloop()`. I also learned the value of checking explicitly for `is not None` in Python so that updating an item’s quantity to 0 is not treated as a cancelled dialog and properly triggers the out-of-stock highlight. Finally, after noticing that modal dialogs initially opened in the top-left corner of the monitor, I wrote a shared `_center_over_parent()` helper function to align dialogs over the active window. During cleanup for the final project, I also added `NumberFormatException` and negative-value validation to `AddItemActivity.java` so that both platforms enforce consistent input rules.

## References

OWASP. (2026a). *Authentication cheat sheet.* OWASP Cheat Sheet Series. <https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html>

OWASP. (2026b). *Input validation cheat sheet.* OWASP Cheat Sheet Series. <https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html>

Python Software Foundation. (2026). *tkinter: Python interface to Tcl/Tk.* Python 3 Documentation. <https://docs.python.org/3/library/tkinter.html>

van Rossum, G., Warsaw, B., & Coghlan, N. (2001). *PEP 8: Style guide for Python code*. Python Software Foundation. <https://peps.python.org/pep-0008/>

