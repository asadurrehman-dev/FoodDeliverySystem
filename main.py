"""Food Delivery Management System (FDMS) - Main Entry Point.

Starts the Flask web application.
"""
import os
from app import app

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f" * Food Delivery Management System (FDMS) Web App")
    print(f" * Running on http://127.0.0.1:{port}")
    app.run(host="0.0.0.0", port=port, debug=True)
