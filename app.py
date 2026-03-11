from flask import Flask, redirect
from src.controllers import controllers

app = Flask(__name__, template_folder='src/templates')

controllers.init_routes(app)

@app.route('/')
def index():
    return redirect('/productos')

if __name__ == "__main__":
    app.run(debug=True)