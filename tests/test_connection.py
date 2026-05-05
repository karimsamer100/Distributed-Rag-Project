import requests
import sys

# Update these to match your main.py
worker_urls = [
    "http://localhost:11434",
    "https://ankle-footprint-anger.ngrok-free.dev",
    "https://overkill-symphony-catnip.ngrok-free.dev",
]

def test_ollama_connections():
    print("=== Ollama Connection Test ===")
    for url in worker_urls:
        print(f"\nTesting: {url}")
        try:
            # Add Ngrok bypass header
            headers = {'ngrok-skip-browser-warning': 'true'}
            # Try to get the list of models (tags)
            response = requests.get(f"{url}/api/tags", headers=headers, timeout=5)
            
            if response.status_code == 200:
                print(f"✅ SUCCESS: Connected to {url}")
                models = response.json().get('models', [])
                model_names = [m['name'] for m in models]
                print(f"   Models available: {model_names}")
            else:
                print(f"⚠️  PARTIAL: Connected, but got status code {response.status_code}")
                
        except requests.exceptions.ConnectionError:
            print(f"❌ FAILED: Could not reach {url}")
            print(f"   Possible reasons:")
            print(f"   1. IP address changed (check friend's IP again).")
            print(f"   2. Friend's Firewall is blocking port 11434.")
            print(f"   3. Friend didn't set OLLAMA_HOST=0.0.0.0 and restart.")
            
        except requests.exceptions.Timeout:
            print(f"❌ FAILED: Connection timed out.")
            
        except Exception as e:
            print(f"❌ ERROR: {e}")

if __name__ == "__main__":
    test_ollama_connections()
