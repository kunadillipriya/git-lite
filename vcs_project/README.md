# LiteGit: A Git-Like Version Control System from Scratch

A lightweight, fully functional version control system built from scratch in Python with zero external dependencies. This project implements the core internals of Git—including content-addressable storage, object serialization/compression, staging indexing, and commit graph traversal.

## 🚀 Key Features

*   **Content-Addressable Storage Engine:** Files are hashed using SHA-1 based on their content, ensuring duplicate file contents are stored only once.
*   **Compression & Durability:** All objects (files, trees, commits) are compressed using `zlib` before being written to the disk.
*   **Staging Area (Index):** A state index matching tracking paths to their content hashes, preparing files for the next snapshot.
*   **Commit Graph & History Traversal:** Commit objects point to parent commits, forming a Directed Acyclic Graph (DAG) that can be traversed backward to output git history logs.

---

## 🛠️ System Architecture

When you run a command in `LiteGit`, here is how data moves through the database:

```mermaid
graph TD
    User[User Command] -->|python vcs.py add| Staging[Index / Staging Map]
    User -->|python vcs.py commit| Commit[Commit Object]
    
    subgraph .vcs/ Database
        Staging -->|Write content mapping| IndexFile[.vcs/index JSON]
        Files[Workspace Files] -->|SHA-1 Hash + zlib| ObjectsFolder[.vcs/objects/xx/xxxx...]
        Commit -->|Points to Index snapshot| ObjectsFolder
        Commit -->|Updates| HEADFile[.vcs/HEAD]
        HEADFile -->|Points to| BranchFile[.vcs/refs/heads/main]
    end
```

---

## 💻 How to Use

### 1. Initialize a Repository
Create the hidden database directory structure:
```bash
python vcs.py init
```
This generates the `.vcs/` directory containing `objects/`, `refs/`, and `HEAD`.

### 2. Stage files for tracking
Create a file and stage it:
```bash
echo "print('Hello World')" > main.py
python vcs.py add main.py
```
This hashes the contents of `main.py`, compresses it, saves it to `.vcs/objects/`, and registers the file in the staging index.

### 3. Commit your changes
Save a snapshot of your staged files:
```bash
python vcs.py commit "Initial commit - added main.py"
```

### 4. Edit, Stage, and Commit again
Modify the file and make a second commit:
```bash
echo "print('Hello World - Version 2')" > main.py
python vcs.py add main.py
python vcs.py commit "Updated print statement in main.py"
```

### 5. View Commit History
Print the complete log tree history:
```bash
python vcs.py log
```

---

## 🔍 Under the Hood: Internal Mechanics

### 1. The Objects Store
Objects are stored inside `.vcs/objects/` using the first two characters of their SHA-1 hash as a subdirectory, and the remaining 38 characters as the filename. For example, if a file hashes to `a94a8fe5ccb...`, it is saved at `.vcs/objects/a9/4a8fe5ccb...`.

Objects can be of three types:
*   **`blob`**: Stores raw file contents (compressed).
*   **`tree`**: Stores a map of the file structure (filenames mapped to their blob hashes).
*   **`commit`**: Stores the metadata (tree hash, parent commit hash, author, date, message).

### 2. Commit Traversal
Each commit links to its parent:
```text
[Commit 2] ---> Points to Parent ---> [Commit 1] ---> Parent: None (Root)
```
When running `log`, the program reads `HEAD` to find the latest commit, prints it, finds its parent, and continues walking down the graph until it reaches the root commit.

---

## 🔮 Future Enhancements
*   [ ] **Checkout:** Implement `checkout <commit_sha>` to reconstruct the workspace using the snapshot stored in a tree object.
*   [ ] **Status:** Implement a `status` command that compares current workspace file hashes with the index file to show untracked/modified files.
*   [ ] **Branching:** Add capability to switch between multiple branches under `refs/heads/`.
