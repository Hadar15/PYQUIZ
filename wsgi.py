#!/usr/bin/env python3
import sys
import os


project_home = '/home/HaidarRadithya/mysite/PYQUIZ'

if project_home not in sys.path:
    sys.path.insert(0, project_home)

vendor_path = os.path.join(project_home, 'vendor')
if os.path.exists(vendor_path) and vendor_path not in sys.path:
    sys.path.insert(0, vendor_path)

if not os.path.exists(project_home):
    raise Exception(f"Project directory not found: {project_home}")

print(f"Working directory: {os.getcwd()}")
print(f"Project home: {project_home}")
print(f"Python path: {sys.path[:3]}")

os.environ.setdefault('FLASK_ENV', 'production')

try:
    from app import app as application
    print("✓ Flask app imported successfully")
    print(f"✓ App name: {application.name}")
    print(f"✓ Database URI: {application.config.get('SQLALCHEMY_DATABASE_URI', 'Not set')}")
except ImportError as e:
    print(f"✗ ImportError: {e}")
    print("\nDebugging info:")
    print(f"  - Current directory: {os.getcwd()}")
    print(f"  - Project home exists: {os.path.exists(project_home)}")
    print(f"  - app.py exists: {os.path.exists(os.path.join(project_home, 'app.py'))}")
    import traceback
    traceback.print_exc()
    raise
except Exception as e:
    print(f"✗ Error importing Flask app: {e}")
    import traceback
    traceback.print_exc()
    raise
