from flask import Flask
from database import init_db

app = Flask(__name__)

init_db()

@app.route('/')
def home():
    return "<h1>Welcome to BlogSpace</h1?<p> Your Blogging Application is running!</p>"

if __name__ == '__main__':
    app.run(debug=True)