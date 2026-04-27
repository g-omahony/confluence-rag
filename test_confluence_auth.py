"""Diagnostic script for Confluence API authentication.

This script tests the Confluence connection step-by-step to identify auth issues.

Usage:
    python test_confluence_auth.py
"""

import os
import requests
from dotenv import load_dotenv
from atlassian import Confluence

load_dotenv()


def test_environment_vars():
    """Test that all required environment variables are set."""
    print("\n" + "=" * 70)
    print("STEP 1: Environment Variables")
    print("=" * 70)

    required_vars = {
        "ATLASSIAN_URL": os.getenv("ATLASSIAN_URL"),
        "ATLASSIAN_USERNAME": os.getenv("ATLASSIAN_USERNAME"),
        "ATLASSIAN_API_TOKEN": os.getenv("ATLASSIAN_API_TOKEN"),
        "CONFLUENCE_SPACE_KEY": os.getenv("CONFLUENCE_SPACE_KEY"),
    }

    all_set = True
    for var_name, var_value in required_vars.items():
        if var_value:
            # Mask sensitive values
            if "TOKEN" in var_name:
                display_value = f"{var_value[:4]}...{var_value[-4:]}" if len(var_value) > 8 else "***"
            elif "USERNAME" in var_name:
                display_value = var_value
            else:
                display_value = var_value
            print(f"  ✓ {var_name}: {display_value}")
        else:
            print(f"  ✗ {var_name}: NOT SET")
            all_set = False

    if not all_set:
        print("\n❌ Missing environment variables. Please update your .env file.")
        return False

    print("\n✓ All environment variables are set")
    return True


def test_url_format():
    """Test that the Atlassian URL is correctly formatted."""
    print("\n" + "=" * 70)
    print("STEP 2: URL Format")
    print("=" * 70)

    url = os.getenv("ATLASSIAN_URL")
    print(f"  URL: {url}")

    if not url:
        print("  ✗ URL not set")
        return False

    if not url.startswith("https://"):
        print("  ⚠️  WARNING: URL should start with https://")
        print("     Example: https://your-domain.atlassian.net")
        return False

    if ".atlassian.net" in url:
        print("  ✓ Cloud instance detected")
    else:
        print("  ℹ️  Non-standard URL (might be self-hosted)")

    # Remove trailing slash if present
    if url.endswith("/"):
        print("  ℹ️  Removing trailing slash from URL")
        url = url.rstrip("/")

    print(f"  ✓ URL format looks correct: {url}")
    return True


def test_basic_connectivity():
    """Test basic HTTP connectivity to Confluence."""
    print("\n" + "=" * 70)
    print("STEP 3: Basic Connectivity")
    print("=" * 70)

    url = os.getenv("ATLASSIAN_URL").rstrip("/")

    try:
        print(f"  Testing connection to {url}...")
        response = requests.get(url, timeout=10)
        print(f"  ✓ Server responded with status code: {response.status_code}")
        return True
    except requests.exceptions.Timeout:
        print(f"  ✗ Connection timeout - server not responding")
        return False
    except requests.exceptions.ConnectionError as e:
        print(f"  ✗ Connection error: {e}")
        return False
    except Exception as e:
        print(f"  ✗ Error: {e}")
        return False


def test_rest_api_endpoint():
    """Test REST API endpoint accessibility."""
    print("\n" + "=" * 70)
    print("STEP 4: REST API Endpoint")
    print("=" * 70)

    base_url = os.getenv("ATLASSIAN_URL").rstrip("/")
    username = os.getenv("ATLASSIAN_USERNAME")
    api_token = os.getenv("ATLASSIAN_API_TOKEN")

    # Test without auth first
    api_url = f"{base_url}/wiki/rest/api/space"
    print(f"  Testing: {api_url}")

    try:
        response = requests.get(api_url, timeout=10)
        print(f"  Response without auth: {response.status_code}")

        if response.status_code == 401:
            print("  ✓ API requires authentication (expected)")
        elif response.status_code == 200:
            print("  ℹ️  API accessible without auth (unusual for Confluence Cloud)")

    except Exception as e:
        print(f"  ✗ Error accessing API endpoint: {e}")
        return False

    # Now test with auth
    print(f"\n  Testing with authentication...")
    print(f"  Username: {username}")
    print(f"  Token: {api_token[:4]}...{api_token[-4:]}")

    try:
        response = requests.get(
            api_url,
            auth=(username, api_token),
            timeout=10
        )
        print(f"  Response with auth: {response.status_code}")

        if response.status_code == 200:
            print("  ✓ Authentication successful!")
            data = response.json()
            print(f"  ✓ Found {data.get('size', 0)} spaces")
            return True
        elif response.status_code == 401:
            print("  ✗ Authentication failed (401 Unauthorized)")
            print("\n  Common causes:")
            print("    1. Incorrect username (should be your email)")
            print("    2. Invalid or expired API token")
            print("    3. Token doesn't have required permissions")
            print("\n  To fix:")
            print("    1. Go to https://id.atlassian.com/manage-profile/security/api-tokens")
            print("    2. Create a new API token")
            print("    3. Update ATLASSIAN_API_TOKEN in your .env file")
            print("    4. Ensure ATLASSIAN_USERNAME is your email address")
            return False
        elif response.status_code == 403:
            print("  ✗ Forbidden (403) - Token valid but lacks permissions")
            return False
        else:
            print(f"  ✗ Unexpected status code: {response.status_code}")
            print(f"  Response: {response.text[:200]}")
            return False

    except Exception as e:
        print(f"  ✗ Error: {e}")
        return False


def test_atlassian_sdk():
    """Test using the atlassian-python-api SDK."""
    print("\n" + "=" * 70)
    print("STEP 5: Atlassian Python SDK")
    print("=" * 70)

    url = os.getenv("ATLASSIAN_URL").rstrip("/")
    username = os.getenv("ATLASSIAN_USERNAME")
    api_token = os.getenv("ATLASSIAN_API_TOKEN")

    try:
        print("  Initializing Confluence client...")
        confluence = Confluence(
            url=url,
            username=username,
            password=api_token,
            cloud=True
        )

        print("  ✓ Client initialized")
        print("\n  Testing API call: get_all_spaces()...")

        spaces = confluence.get_all_spaces(start=0, limit=10)

        if spaces and 'results' in spaces:
            print(f"  ✓ Successfully retrieved spaces!")
            print(f"  ✓ Found {len(spaces['results'])} spaces:")
            for space in spaces['results']:
                print(f"     - {space['key']}: {space['name']}")
            return True
        else:
            print(f"  ⚠️  Unexpected response format: {spaces}")
            return False

    except Exception as e:
        error_str = str(e)
        print(f"  ✗ SDK Error: {error_str}")

        if "401" in error_str or "Unauthorized" in error_str:
            print("\n  This is a 401 Unauthorized error.")
            print("  Your credentials are not being accepted by Confluence.")
            print("\n  Checklist:")
            print("    □ Is ATLASSIAN_USERNAME your full email address?")
            print("    □ Did you create the API token at https://id.atlassian.com/manage-profile/security/api-tokens?")
            print("    □ Did you copy the ENTIRE token (they can be quite long)?")
            print("    □ Is your .env file in the correct directory?")
            print("    □ Did you restart your terminal after updating .env?")

        return False


def test_specific_space():
    """Test access to the specific space configured."""
    print("\n" + "=" * 70)
    print("STEP 6: Specific Space Access")
    print("=" * 70)

    url = os.getenv("ATLASSIAN_URL").rstrip("/")
    username = os.getenv("ATLASSIAN_USERNAME")
    api_token = os.getenv("ATLASSIAN_API_TOKEN")
    space_key = os.getenv("CONFLUENCE_SPACE_KEY")

    if not space_key:
        print("  ⚠️  CONFLUENCE_SPACE_KEY not set, skipping")
        return True

    print(f"  Testing access to space: {space_key}")

    try:
        confluence = Confluence(
            url=url,
            username=username,
            password=api_token,
            cloud=True
        )

        print(f"  Getting space details...")
        space = confluence.get_space(space_key)

        if space:
            print(f"  ✓ Successfully accessed space!")
            print(f"     Name: {space.get('name')}")
            print(f"     Key: {space.get('key')}")
            print(f"     Type: {space.get('type')}")

            # Try to get pages from the space
            print(f"\n  Getting pages from space...")
            pages = confluence.get_all_pages_from_space(space_key, start=0, limit=5)

            if pages:
                print(f"  ✓ Found {len(pages)} pages (showing first 5):")
                for page in pages[:5]:
                    print(f"     - {page['id']}: {page['title']}")
            else:
                print(f"  ℹ️  No pages found in space (might be empty)")

            return True
        else:
            print(f"  ✗ Could not access space '{space_key}'")
            return False

    except Exception as e:
        error_str = str(e)
        print(f"  ✗ Error: {error_str}")

        if "404" in error_str:
            print(f"\n  Space '{space_key}' not found.")
            print("  Make sure the space key is correct (it's case-sensitive)")
        elif "403" in error_str:
            print(f"\n  Access forbidden to space '{space_key}'")
            print("  Your account may not have permission to access this space")

        return False


def main():
    """Run all diagnostic tests."""
    print("\n" + "=" * 70)
    print("CONFLUENCE API AUTHENTICATION DIAGNOSTICS")
    print("=" * 70)

    tests = [
        ("Environment Variables", test_environment_vars),
        ("URL Format", test_url_format),
        ("Basic Connectivity", test_basic_connectivity),
        ("REST API Endpoint", test_rest_api_endpoint),
        ("Atlassian SDK", test_atlassian_sdk),
        ("Specific Space Access", test_specific_space),
    ]

    results = []
    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, result))

            if not result and name in ["Environment Variables", "REST API Endpoint"]:
                print(f"\n⚠️  Critical test '{name}' failed. Stopping diagnostics.")
                break

        except Exception as e:
            print(f"\n✗ Test '{name}' crashed: {e}")
            import traceback
            traceback.print_exc()
            results.append((name, False))
            break

    # Summary
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)

    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"  {status}: {name}")

    all_passed = all(result for _, result in results)

    if all_passed:
        print("\n✓ All tests passed! Your Confluence connection is working.")
        print("  You can now run: python test_loader.py")
    else:
        print("\n❌ Some tests failed. Please fix the issues above before proceeding.")
        print("\nQuick troubleshooting guide:")
        print("  1. Verify your email is correct in ATLASSIAN_USERNAME")
        print("  2. Create a fresh API token at:")
        print("     https://id.atlassian.com/manage-profile/security/api-tokens")
        print("  3. Copy the ENTIRE token to ATLASSIAN_API_TOKEN (no spaces)")
        print("  4. Make sure your .env file is in: /Users/gomahony/dev/confluence-rag/")
        print("  5. Restart your terminal after updating .env")

    print("\n" + "=" * 70)


if __name__ == "__main__":
    main()
