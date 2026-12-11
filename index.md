**Navigation** [Home (Self-Assessment)](index.md) | [Code Review Video](code-review.md) | [Enhancement 1: Software Design](enhancement-1.md) | [Enhancement 2: Algorithms](enhancement-2.md) | [Enhancement 3: Databases](enhancement-3.md)

# Professional Self-Assessment 

## Part A: Professional Introduction & Program-Wide Growth

Completing my Bachelor of Science in Computer Science and building this ePortfolio has dramatically changed how I approach software from the ground up. Earlier in the program, my work focused on smaller, self-contained exercises, such as learning Python and Java syntax or writing standalone scripts to solve single problems. As I moved into higher level coursework like full-stack development, software design, and this capstone, those individual pieces started connecting into a bigger picture. Instead of looking at a program as a handful of isolated functions, I now think through the entire lifecycle of an application, from gathering requirements and designing data models to testing edge cases and securing how information moves between systems. As a small business owner running Avalla’s Arts, I also highly value software that solves real, everyday problems cleanly and reliably. I want to be a developer who doesn’t just write code, but who looks at a problem and can design solutions in a variety of creative ways. That mindset shapes the kind of developer I want to be as I step into the computer science field. 

### Collaborating in a Team Environment

As an online student, recreating the day-to-day experience of working with a development team is difficult. Still, course discussions across the program gave me steady exposure to how other developers think through the same problem from completely different angles, showing me how diverse viewpoints strengthen development teams. I also learned that collaboration in software engineering happens just as much through the code itself as it does in meetings. Writing clear, contextual comments, following consistent style conventions, and conducting structured code reviews ensure that another developer can open my work, understand why a choice was made, and build on it without guessing. This mindset directly supports a collaborative environment. 

### Communicating with Stakeholders

Working closely with project rubrics, technical specifications, and instructor feedback throughout my degree mirrored communicating with real-world stakeholders. In every course, the requirements laid out up front for each assignment defined exactly what success looked like. Each grade received provided direct feedback of how well I fulfilled the requirements, and instructor feedback helped shape high-quality final products. Those experiences taught me to listen carefully to what a stakeholder needs, and to reach out to communicate honestly when challenges come up. Several courses also taught me to tailor how I communicate to the person reading or listening. Not everyone evaluating a software project has a technical background, so I make a point of translating complex development decisions into plain language while still keeping the technical details accurate for engineers. This ensures I can communicate effectively and professionally to a diverse range of individuals. 

### Data Structures and Algorithms

My coursework in data structures and algorithms taught me to look past whether a solution simply works and ask how well it will hold up as data grows. Choosing the right structure, such as using hash maps and sets for fast lookups instead of scanning nested lists, directly affects speed, memory, and user experience. More importantly, I learned how to break down logic with pseudocode before writing actual code and how to weigh trade-offs when there is no one perfect answer. I aim for solutions that are predictable, maintainable, scalable, and easy to verify. 

### Software Engineering and Databases

Making the move from introductory programming into full-stack development and database coursework showed me how structure and planning keep larger projects organized and manageable. Applying the software development lifecycle helped me set realistic milestones, separate the user interface from backend logic, and rely on automated unit testing to catch issues early rather than hoping manual checks find every bug. On the database side, working with both relational SQL databases and document-based NoSQL databases taught me how to think carefully about schemas, indexes, and data integrity so information stays consistent even when different systems work together.

### Developing a Security Mindset

The biggest shift in my development habits has been treating security as a starting proactive requirement rather than a reactive afterthought. Across my coursework, I learned to look for potential weaknesses early in the design phase and assume that any external input could possibly be malicious. In practice, that meant validating all data explicitly, using parameterized database queries, never storing plain-text passwords, keeping sensitive keys out of public source code, and designing classes and schemas with future changes in mind. This ensures that code security holds up even as a project evolves and grows in the future.

## Part B: How the Portfolio Fits Together & Five Course Outcomes Summary

The technical artifacts in this ePortfolio follow the evolution of a single real-world project: Avalla’s Inventory System. The project began as a standalone CS-360 Android mobile inventory management app (“InventoryApp”) that stored items locally in SQLite and sent SMS alerts when stock hit zero. Before writing any code, I recorded an informal Code Review evaluating the original app’s structure, security gaps, and scalability limits, then mapped out three connected enhancements to turn it into a cross-platform, offline-first inventory system for my small business, Avalla’s Arts. 

Each enhancement builds directly on the others to form one complete application. In Enhancement One (Software Design and Engineering), I built a modular Windows desktop companion app in Python using tkinter and ttk, separating the controller, login screen, searchable dashboard, and modal dialogs so inventory can be managed on this platform alongside the Android version. In Enhancement Two (Algorithms and Data Structures), I engineered an offline-first sync engine, a local threaded HTTP sync bridge, and an Android sync client, all of which were tested and verified to allow edits made offline on either device to reconcile automatically without losing or corrupting data. In Enhancement Three (Databases), I upgraded Android SQLite to a sync-ready schema and paired it with MongoDB Community Edition using strict $jsonSchema validation, UUIDv4 unique indexes, soft-delete tombstones, salted password hashing, and JWT authentication. 

Together, the Code Review, original and enhanced codebases, narratives, and this self-assessment fully demonstrate all five Computer Science Capstone Course Outcomes:
- **Outcome 1 (Building Collaborative Environments):** Demonstrated through my structured Code Review walkthrough, contextual in-code comments and docstrings across both Python and Java, and the multi-platform design that supports both handheld mobile use and desktop management.
- **Outcome 2 (Professional Oral, Written, and Visual Communication):** Demonstrated through my Code Review video and audio, architecture diagrams, PEP 8 code legibility compliance, my organized GitHub Pages ePortfolio, narratives, and this self-assessment, which are written clearly for both technical and non-technical audiences.
- **Outcome 3 (Algorithmic Principles and Managing Trade-offs):** Demonstrated through upfront pseudocode and design planning, replacing quadratic O(N * M) comparisons with linear O(N + M) hash-map reconciliation, deterministic Last-Write-Wins conflict resolution and tombstone tie-breaking, and reconciling SQLite and MongoDB data type requirements and trade-offs.
- **Outcome 4 (Well-Founded Techniques, Skills, and Tools):** Demonstrated through SDLC milestone tracking, modular dependency-injected architecture, and automated unittest suites that achieve high coverage including database rules, JWT security, and sync edge cases. Also demonstrated through the delivery of a practical business tool as a real-world solution for Avalla’s Arts’ inventory needs.
- **Outcome 5 (Developing a Security Mindset):** Demonstrated by spotting design flaws early during the Code Review, replacing plain-text passwords with salted bcrypt and SHA-256 hashing, enforcing parameterized SQLite queries and $jsonSchema validation, fixing JWT authentication bugs, capping HTTP payloads at 1 MB, and moving signing secrets into environment variables with a secure fallback. 


## Project Artifacts Quick Links

- [Informal Code Review Video & Summary](code-review.md)
- [Original CS-360 Android Artifact (Baseline Code)](https://github.com/Avallas-Arts/avallas-arts.github.io/tree/main/artifacts/original-cs360)
- [Enhanced Desktop Application (Python / Tkinter / MongoDB)](https://github.com/Avallas-Arts/avallas-arts.github.io/tree/main/artifacts/enhanced-desktop)
- [Enhanced Android Application (Java / SQLite / Sync Client)](https://github.com/Avallas-Arts/avallas-arts.github.io/tree/main/artifacts/enhanced-android)
