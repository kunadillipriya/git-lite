import os
import sys
import hashlib
import zlib
import time
import json

VCS_DIR = ".vcs"

def get_db_paths():
    """Helper to return pathing variables."""
    objects_dir = os.path.join(VCS_DIR, "objects")
    index_path = os.path.join(VCS_DIR, "index")
    head_path = os.path.join(VCS_DIR, "HEAD")
    return objects_dir, index_path, head_path

def init():
    """Initialize a new VCS repository."""
    if os.path.exists(VCS_DIR):
        print(f"VCS repository already initialized in {os.path.abspath(VCS_DIR)}")
        return
        
    os.makedirs(os.path.join(VCS_DIR, "objects"), exist_ok=True)
    os.makedirs(os.path.join(VCS_DIR, "refs", "heads"), exist_ok=True)
    
    # Write HEAD pointing to main branch
    with open(os.path.join(VCS_DIR, "HEAD"), "w") as f:
        f.write("ref: refs/heads/main\n")
        
    # Initialize an empty index file (staging area)
    with open(os.path.join(VCS_DIR, "index"), "w") as f:
        json.dump({}, f)
        
    print(f"Initialized empty VCS repository in {os.path.abspath(VCS_DIR)}")

def hash_and_store_object(data, obj_type="blob"):
    """Hash the data, compress it, write to object store, and return the hash."""
    # Prefix data with its type and size
    header = f"{obj_type} {len(data)}\0".encode("utf-8")
    full_data = header + data if isinstance(data, bytes) else header + data.encode("utf-8")
    
    # Compute SHA-1
    sha1 = hashlib.sha1(full_data).hexdigest()
    
    # Compress data
    compressed = zlib.compress(full_data)
    
    # Save file in .vcs/objects/xx/xxxxxxxx...
    obj_dir = os.path.join(VCS_DIR, "objects", sha1[:2])
    os.makedirs(obj_dir, exist_ok=True)
    obj_path = os.path.join(obj_dir, sha1[2:])
    
    with open(obj_path, "wb") as f:
        f.write(compressed)
        
    return sha1

def read_object(sha1):
    """Decompress, parse header, and return raw content of an object."""
    obj_path = os.path.join(VCS_DIR, "objects", sha1[:2], sha1[2:])
    if not os.path.exists(obj_path):
        raise FileNotFoundError(f"Object {sha1} not found")
        
    with open(obj_path, "rb") as f:
        compressed = f.read()
        
    decompressed = zlib.decompress(compressed)
    
    # Split header and content
    header, content = decompressed.split(b"\0", 1)
    obj_type, size = header.decode("utf-8").split(" ")
    return obj_type, content

def add(filepath):
    """Stage a file for the next commit."""
    if not os.path.exists(filepath):
        print(f"Error: file '{filepath}' does not exist.")
        return
        
    with open(filepath, "rb") as f:
        data = f.read()
        
    # Store in object database
    sha1 = hash_and_store_object(data, "blob")
    
    # Update index
    _, index_path, _ = get_db_paths()
    with open(index_path, "r") as f:
        index = json.load(f)
        
    index[filepath] = sha1
    
    with open(index_path, "w") as f:
        json.dump(index, f, indent=4)
        
    print(f"Staged {filepath} (hash: {sha1[:7]})")

def commit(message):
    """Create a commit representing the current state of the staging area (index)."""
    _, index_path, head_path = get_db_paths()
    
    with open(index_path, "r") as f:
        index = json.load(f)
        
    if not index:
        print("Nothing staged to commit (index is empty).")
        return
        
    # 1. Store index map as a "tree" object
    tree_data = json.dumps(index).encode("utf-8")
    tree_sha = hash_and_store_object(tree_data, "tree")
    
    # 2. Find parent commit from HEAD
    parent_sha = None
    if os.path.exists(head_path):
        with open(head_path, "r") as f:
            head_content = f.read().strip()
            
        if head_content.startswith("ref:"):
            ref_path = os.path.join(VCS_DIR, head_content.split(" ")[1])
            if os.path.exists(ref_path):
                with open(ref_path, "r") as ref_f:
                    parent_sha = ref_f.read().strip()
        else:
            parent_sha = head_content
            
    # 3. Create Commit Object Content
    commit_lines = [f"tree {tree_sha}"]
    if parent_sha:
        commit_lines.append(f"parent {parent_sha}")
    commit_lines.append(f"author CSE Student <student@cse.edu>")
    commit_lines.append(f"date {int(time.time())}")
    commit_lines.append("")
    commit_lines.append(message)
    
    commit_content = "\n".join(commit_lines)
    commit_sha = hash_and_store_object(commit_content.encode("utf-8"), "commit")
    
    # 4. Update Branch Reference
    if os.path.exists(head_path):
        with open(head_path, "r") as f:
            head_content = f.read().strip()
            
        if head_content.startswith("ref:"):
            ref_path = os.path.join(VCS_DIR, head_content.split(" ")[1])
            os.makedirs(os.path.dirname(ref_path), exist_ok=True)
            with open(ref_path, "w") as ref_f:
                ref_f.write(commit_sha)
        else:
            with open(head_path, "w") as f:
                f.write(commit_sha)
                
    print(f"[{commit_sha[:7]}] {message}")

def log():
    """Display commit history log."""
    _, _, head_path = get_db_paths()
    if not os.path.exists(head_path):
        print("No commits yet.")
        return
        
    with open(head_path, "r") as f:
        head_content = f.read().strip()
        
    commit_sha = None
    if head_content.startswith("ref:"):
        ref_path = os.path.join(VCS_DIR, head_content.split(" ")[1])
        if os.path.exists(ref_path):
            with open(ref_path, "r") as ref_f:
                commit_sha = ref_f.read().strip()
    else:
        commit_sha = head_content
        
    if not commit_sha:
        print("No commits yet.")
        return
        
    # Traverse backwards using parent hashes
    while commit_sha:
        obj_type, content = read_object(commit_sha)
        lines = content.decode("utf-8").split("\n")
        
        metadata = {}
        msg_lines = []
        parsing_msg = False
        
        for line in lines:
            if parsing_msg:
                msg_lines.append(line)
            elif line == "":
                parsing_msg = True
            else:
                parts = line.split(" ", 1)
                metadata[parts[0]] = parts[1]
                
        print("-" * 50)
        print(f"Commit: {commit_sha}")
        print(f"Author: {metadata.get('author')}")
        print(f"Date:   {time.ctime(int(metadata.get('date', 0)))}")
        print(f"\n    {msg_lines[0] if msg_lines else ''}\n")
        
        # Move to parent commit
        commit_sha = metadata.get("parent")

def main():
    if len(sys.argv) < 2:
        print("Usage: python vcs.py [init | add <file> | commit <msg> | log]")
        return
        
    cmd = sys.argv[1].lower()
    
    if cmd == "init":
        init()
    elif cmd == "add":
        if len(sys.argv) < 3:
            print("Usage: python vcs.py add <filepath>")
            return
        add(sys.argv[2])
    elif cmd == "commit":
        if len(sys.argv) < 3:
            print("Usage: python vcs.py commit <message>")
            return
        commit(sys.argv[2])
    elif cmd == "log":
        log()
    else:
        print(f"Unknown command: {cmd}")

if __name__ == "__main__":
    main()
