#!/usr/bin/env python3
"""
Test script to verify VM and Server runners are properly registered
"""

import sys
import os

# Add the project directory to Python path
sys.path.insert(0, '/Users/mazharuislam/works/Python project/wf-builder')

def test_runner_registration():
    """Test if VM and Server runners are registered properly"""
    print("🧪 Testing VM and Server Runner Registration...")
    print("=" * 50)
    
    try:
        # Import the wfcore module which should register all runners
        from wfcore.registry import get_runner
        from wfcore.registry import _REGISTRY
        
        print("✅ Successfully imported wfcore modules")
        
        # Check if VM runner is registered
        print("\n🔍 Checking VM Runner registration...")
        vm_runner_class = get_runner("runVM")
        if vm_runner_class:
            print(f"✅ VM Runner found: {vm_runner_class.__name__}")
            print(f"   Tool name: {vm_runner_class.tool_name}")
        else:
            print("❌ VM Runner not found")
        
        # Check if Server runner is registered
        print("\n🔍 Checking Server Runner registration...")
        server_runner_class = get_runner("runServer")
        if server_runner_class:
            print(f"✅ Server Runner found: {server_runner_class.__name__}")
            print(f"   Tool name: {server_runner_class.tool_name}")
        else:
            print("❌ Server Runner not found")
        
        # List all registered tools
        print(f"\n📋 All registered tools ({len(_REGISTRY)} total):")
        for tool_name, tool_class in _REGISTRY.items():
            print(f"   • {tool_name}: {tool_class.__name__}")
        
        # Test basic instantiation
        print("\n🧪 Testing runner class availability...")
        if vm_runner_class:
            print(f"✅ VM Runner class available: {vm_runner_class.__name__}")
        
        if server_runner_class:
            print(f"✅ Server Runner class available: {server_runner_class.__name__}")
        
        print("\n🎉 Runner registration test completed!")
        return vm_runner_class is not None and server_runner_class is not None
        
    except ImportError as e:
        print(f"❌ Failed to import wfcore modules: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

def test_docker_availability():
    """Test if Docker is available"""
    print("\n🐳 Testing Docker availability...")
    print("=" * 30)
    
    try:
        import docker
        client = docker.from_env()
        
        # Test Docker connection
        client.ping()
        print("✅ Docker is available and running")
        
        # Get Docker info
        info = client.info()
        print(f"   Docker version: {info.get('ServerVersion', 'Unknown')}")
        print(f"   Containers: {info.get('Containers', 0)}")
        print(f"   Images: {info.get('Images', 0)}")
        
        return True
        
    except ImportError:
        print("❌ Docker package not installed")
        return False
    except Exception as e:
        print(f"❌ Docker not available: {e}")
        return False

def test_required_dependencies():
    """Test if all required dependencies are available"""
    print("\n📦 Testing required dependencies...")
    print("=" * 35)
    
    dependencies = [
        "docker",
        "pydantic", 
        "django",
        "celery"
    ]
    
    missing = []
    for dep in dependencies:
        try:
            __import__(dep)
            print(f"✅ {dep}")
        except ImportError:
            print(f"❌ {dep} - MISSING")
            missing.append(dep)
    
    if missing:
        print(f"\n⚠️  Missing dependencies: {', '.join(missing)}")
        return False
    else:
        print("\n✅ All dependencies available")
        return True

def main():
    """Main test function"""
    print("🚀 VM and Server Runner Validation")
    print("=" * 60)
    
    # Run all tests
    tests = [
        ("Required Dependencies", test_required_dependencies),
        ("Docker Availability", test_docker_availability), 
        ("Runner Registration", test_runner_registration)
    ]
    
    results = []
    for test_name, test_func in tests:
        print(f"\n{'='*20} {test_name} {'='*20}")
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ Test '{test_name}' failed with exception: {e}")
            results.append((test_name, False))
    
    # Summary
    print(f"\n{'='*60}")
    print("📊 TEST SUMMARY")
    print(f"{'='*60}")
    
    passed = 0
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"   {test_name}: {status}")
        if result:
            passed += 1
    
    print(f"\nTests passed: {passed}/{len(results)}")
    
    if passed == len(results):
        print("🎉 All tests passed! VM and Server runners are ready to use.")
    else:
        print("⚠️  Some tests failed. Please check the issues above.")
    
    return passed == len(results)

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
