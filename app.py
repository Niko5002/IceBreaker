from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv

load_dotenv()

from ice_breaker import ice_break_with
from third_parties.linkedin import ProfileNotFoundError


app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/process", methods=["POST"])
def process():
    name = request.form["name"]
    try:
        summary_and_facts, interests, ice_breakers, profile_pic_url = ice_break_with(
            name=name
        )
    except ProfileNotFoundError:
        app.logger.exception("LinkedIn lookup failed")
        return jsonify({"error": f"No LinkedIn profile found for {name}."}), 404

    return jsonify(
        {
            "summary_and_facts": summary_and_facts.to_dict(),
            "interests": interests.to_dict(),
            "ice_breakers": ice_breakers.to_dict(),
            "picture_url": profile_pic_url,
        }
    )


if __name__ == "__main__":

    app.run(host="0.0.0.0", debug=True)
