import subprocess
import sys

if __name__ == "__main__":
    print("==============================================================")
    print("  Starting AI Plant Disease Detection Backend Server...")
    print("==============================================================")
    print("\nPress Ctrl+C to stop the server.\n")
    try:
        subprocess.run(["uvicorn", "backend.app.main:app", "--reload"])
    except KeyboardInterrupt:
        print("\nServer stopped.")
    except Exception as e:
        print(f"\nAn error occurred while launching the server: {e}")
