"""Quick run script for development"""
import sys
import os
import subprocess
import uvicorn

def check_and_restart_with_correct_python():
    """Check Python version and restart with Python 3.11 if needed"""
    py_version = sys.version_info
    
    # If running with Python 3.13, restart with Python 3.11
    if py_version.major == 3 and py_version.minor >= 13:
        python311_path = r"C:\Users\Lenovo\AppData\Local\Programs\Python\Python311\python.exe"
        
        if os.path.exists(python311_path):
            print("⚠️  Detected Python 3.13+, restarting with Python 3.11...\n")
            # Restart with Python 3.11
            subprocess.run([python311_path] + sys.argv)
            sys.exit(0)
        else:
            print("❌ Python 3.11 not found. Please install Python 3.11 or run with:")
            print(f"   py -3.11 run.py")
            sys.exit(1)

def check_environment():
    """Check if environment is properly configured"""
    print("🔍 Checking environment...")
    
    # Check Python version
    py_version = sys.version_info
    print(f"   Python version: {py_version.major}.{py_version.minor}.{py_version.micro}")
    
    if py_version.major == 3 and py_version.minor < 11:
        print("   ⚠️  Warning: Python 3.11+ recommended")
        return False
    
    # Check required packages
    missing = []
    try:
        import fastapi
    except ImportError:
        missing.append("fastapi")
    
    try:
        import pymongo
    except ImportError:
        missing.append("pymongo")
    
    try:
        import redis
    except ImportError:
        missing.append("redis")
    
    try:
        import implicit
    except ImportError:
        missing.append("implicit")
    
    if missing:
        print(f"   ❌ Missing packages: {', '.join(missing)}")
        print("\n   Run: pip install -r requirements.txt")
        return False
    
    print("   ✅ Required packages installed")
    return True

def main():
    """Main entry point"""
    # First check if we need to restart with correct Python version
    check_and_restart_with_correct_python()
    
    print("\n" + "="*70)
    print("🚀 RCM SYSTEM - COLLABORATIVE FILTERING RECOMMENDATION ENGINE")
    print("="*70 + "\n")
    
    # Check environment (but don't exit if missing packages, let uvicorn fail naturally)
    check_environment()
    
    print("\n📊 Model Information:")
    
    # Check if model exists
    model_path = "lightfm_model.pkl"
    if os.path.exists(model_path):
        model_size = os.path.getsize(model_path) / 1024
        print(f"   ✅ Model found: {model_size:.1f} KB")
    else:
        print(f"   ⚠️  Model not found at {model_path}")
        print("   Run: python train_implicit.py")
    
    print("\n" + "="*70)
    print("🌐 Starting server on http://localhost:8004")
    print("📚 API Docs: http://localhost:8004/docs")
    print("="*70 + "\n")
    
    try:
        uvicorn.run(
            "app.main:app",
            host="0.0.0.0",
            port=8004,
            reload=True,
            log_level="info",
            access_log=True
        )
    except KeyboardInterrupt:
        print("\n\n" + "="*70)
        print("🛑 Server stopped by user")
        print("="*70)
    except Exception as e:
        print(f"\n❌ Error starting server: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
