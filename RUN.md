# Steps to install the requirements.txt

 Linux  + windows
1. cd backend
2. python -m venv venv
3. source venv/bin/activate -> Linux
3. venv\Scripts\activate -> windows

4.pip install -r requirements.txt

Run - uvicorn api.main:app --reload