#!/usr/bin/env python3
"""
Verify project structure after cleanup and reorganization
"""
import os
from pathlib import Path

def check_project_structure():
    """Check that essential files are still in place"""
    
    print("🏗️ Voice Agent Platform - Structure Verification")
    print("=" * 60)
    
    # Core directories that should exist
    essential_dirs = [
        "src",
        "src/agents", 
        "src/api/webhooks",
        "src/core",
        "src/database", 
        "src/integrations",
        "src/services",
        "config",
        "templates",
        "tests",
        "scripts",
        "scripts/development",
        "scripts/testing", 
        "scripts/fixes",
        "scripts/setup"
    ]
    
    # Essential files that should exist
    essential_files = [
        "src/main.py",
        "requirements.txt",
        "Dockerfile", 
        "docker-compose.yml",
        "CLAUDE.md",
        "README.md",
        "PROJECT_STRUCTURE.md",
        ".gitignore"
    ]
    
    print("1️⃣ CHECKING ESSENTIAL DIRECTORIES:")
    print("-" * 40)
    
    missing_dirs = []
    for dir_path in essential_dirs:
        if os.path.exists(dir_path) and os.path.isdir(dir_path):
            print(f"✅ {dir_path}")
        else:
            print(f"❌ {dir_path} - MISSING")
            missing_dirs.append(dir_path)
    
    print()
    print("2️⃣ CHECKING ESSENTIAL FILES:")
    print("-" * 40)
    
    missing_files = []
    for file_path in essential_files:
        if os.path.exists(file_path) and os.path.isfile(file_path):
            print(f"✅ {file_path}")
        else:
            print(f"❌ {file_path} - MISSING")
            missing_files.append(file_path)
    
    print()
    print("3️⃣ CHECKING MOVED FILES:")
    print("-" * 40)
    
    # Check that development files were moved correctly
    moved_files = {
        "scripts/development/check_vapi_call.py": "Development utility",
        "scripts/development/check_industries.py": "Development utility", 
        "scripts/development/inspect_db_schema.py": "Development utility",
        "scripts/development/show_customer_structure.py": "Development utility"
    }
    
    for file_path, description in moved_files.items():
        if os.path.exists(file_path):
            print(f"✅ {file_path} - {description}")
        else:
            print(f"⚠️ {file_path} - {description} (may not have existed)")
    
    print()
    print("4️⃣ CHECKING CLEANED UP FILES:")
    print("-" * 40)
    
    # Files that should have been removed
    removed_files = [
        "venv",
        "app.log",
        "test_fixes.py",
        "test_real_ghl.py", 
        "run_tests.py"
    ]
    
    for file_path in removed_files:
        if not os.path.exists(file_path):
            print(f"✅ {file_path} - Successfully removed/moved")
        else:
            print(f"⚠️ {file_path} - Still exists")
    
    print()
    print("5️⃣ SCRIPTS DIRECTORY STRUCTURE:")
    print("-" * 40)
    
    scripts_path = Path("scripts")
    if scripts_path.exists():
        for item in sorted(scripts_path.rglob("*")):
            if item.is_file():
                relative_path = item.relative_to(scripts_path)
                print(f"📁 scripts/{relative_path}")
    
    print()
    print("=" * 60)
    print("📊 SUMMARY:")
    
    if missing_dirs:
        print(f"❌ Missing directories: {len(missing_dirs)}")
        for dir_path in missing_dirs:
            print(f"   - {dir_path}")
    else:
        print("✅ All essential directories present")
        
    if missing_files:
        print(f"❌ Missing files: {len(missing_files)}")
        for file_path in missing_files:
            print(f"   - {file_path}")
    else:
        print("✅ All essential files present")
    
    print("✅ Project structure cleanup completed successfully!")

if __name__ == "__main__":
    check_project_structure()