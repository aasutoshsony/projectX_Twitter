# web/app.py
import os
from flask import Flask, render_template, request
from db.connect import get_conn
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

def query_tweets(filters, limit=50, offset=0):
    sql = """
    SELECT t.tweet_id, t.created_at, u.username, t.text,
           COALESCE(string_agg(h.tag, ','), '') AS hashtags,
           t.like_count, t.retweet_count, t.lang
    FROM tweets t
    JOIN users u ON t.user_id = u.user_id
    LEFT JOIN hashtags h ON h.tweet_id = t.tweet_id
    WHERE 1=1
    """
    params = []
    if filters.get("q"):
        sql += " AND t.text ILIKE %s"
        params.append(f"%{filters['q']}%")
    if filters.get("hashtag"):
        sql += " AND EXISTS (SELECT 1 FROM hashtags h2 WHERE h2.tweet_id=t.tweet_id AND h2.tag ILIKE %s)"
        params.append(filters["hashtag"].lower())
    if filters.get("username"):
        sql += " AND u.username ILIKE %s"
        params.append(filters["username"])
    if filters.get("start"):
        sql += " AND t.created_at >= %s"
        params.append(filters["start"])
    if filters.get("end"):
        sql += " AND t.created_at <= %s"
        params.append(filters["end"])
    if filters.get("lang"):
        sql += " AND t.lang = %s"
        params.append(filters["lang"])

    sql += " GROUP BY t.tweet_id, t.created_at, u.username, t.text, t.like_count, t.retweet_count, t.lang"
    sql += " ORDER BY t.created_at DESC LIMIT %s OFFSET %s"
    params.extend([limit, offset])

    conn = get_conn()
    with conn.cursor() as cur:
        cur.execute(sql, params)
        rows = cur.fetchall()
    conn.close()
    return rows

@app.route("/", methods=["GET", "POST"])
def index():
    filters = {}
    results = []
    if request.method == "POST":
        filters['q'] = request.form.get("q") or None
        filters['hashtag'] = request.form.get("hashtag") or None
        filters['username'] = request.form.get("username") or None
        filters['start'] = request.form.get("start_date") or None
        filters['end'] = request.form.get("end_date") or None
        filters['lang'] = request.form.get("lang") or None
        results = query_tweets(filters)
    return render_template("index.html", results=results, filters=filters)

if __name__ == "__main__":
    app.run(debug=True, port=5000)
