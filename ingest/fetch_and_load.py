# ingest/fetch_and_load.py
import os
import time
import json
import argparse
import requests
from db.connect import get_conn
from dotenv import load_dotenv

load_dotenv()

SEARCH_URL = "https://api.twitter.com/2/tweets/search/recent"  # X API v2 recent search

HEADERS = {
    "Authorization": f"Bearer {os.getenv('X_BEARER_TOKEN', '')}"
}

def fetch(query, next_token=None, max_results=50):
    params = {
        "query": query,
        "max_results": max_results,
        "tweet.fields": "created_at,public_metrics,lang,entities,author_id",
        "user.fields": "created_at,public_metrics,username,name,verified",
        "expansions": "author_id",
    }
    if next_token:
        params["next_token"] = next_token

    r = requests.get(SEARCH_URL, headers=HEADERS, params=params, timeout=30)
    if r.status_code == 429:
        # basic exponential backoff
        print("Rate limit hit; sleeping 60s")
        time.sleep(60)
        return fetch(query, next_token, max_results)
    r.raise_for_status()
    return r.json()

def parse_and_upsert(conn, payload, topic_query):
    """
    payload is the JSON returned by X API v2.
    We'll upsert users, tweets, hashtags, topics, tweet_topics.
    """
    with conn.cursor() as cur:
        # create a topics row and get topic_id
        cur.execute("INSERT INTO topics (query) VALUES (%s) RETURNING topic_id", (topic_query,))
        topic_id = cur.fetchone()[0]

        # build user map from includes
        users = {}
        for u in payload.get("includes", {}).get("users", []):
            uid = u.get("id")
            users[uid] = {
                "user_id": uid,
                "username": u.get("username"),
                "display_name": u.get("name"),
                "created_at": u.get("created_at"),
                "followers_count": u.get("public_metrics", {}).get("followers_count"),
                "verified": u.get("verified")
            }
            # upsert user
            cur.execute("""
                INSERT INTO users (user_id, username, display_name, created_at, followers_count, verified)
                VALUES (%s,%s,%s,%s,%s,%s)
                ON CONFLICT (user_id) DO UPDATE SET
                  username = EXCLUDED.username,
                  display_name = EXCLUDED.display_name,
                  created_at = COALESCE(users.created_at, EXCLUDED.created_at),
                  followers_count = EXCLUDED.followers_count,
                  verified = EXCLUDED.verified
            """, (uid, users[uid]["username"], users[uid]["display_name"], users[uid]["created_at"], users[uid]["followers_count"], users[uid]["verified"]))

        # insert tweets and hashtags
        for t in payload.get("data", []):
            tid = t.get("id")
            author_id = t.get("author_id")
            text = t.get("text")
            created_at = t.get("created_at")
            lang = t.get("lang")
            pm = t.get("public_metrics", {})
            like_count = pm.get("like_count", 0)
            retweet_count = pm.get("retweet_count", 0)
            reply_count = pm.get("reply_count", 0)
            quote_count = pm.get("quote_count", 0)

            cur.execute("""
                INSERT INTO tweets (tweet_id, user_id, text, created_at, lang, like_count, retweet_count, reply_count, quote_count)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (tweet_id) DO UPDATE SET
                  text = EXCLUDED.text,
                  like_count = EXCLUDED.like_count,
                  retweet_count = EXCLUDED.retweet_count,
                  reply_count = EXCLUDED.reply_count,
                  quote_count = EXCLUDED.quote_count
            """, (tid, author_id, text, created_at, lang, like_count, retweet_count, reply_count, quote_count))

            # hashtags from entities
            entities = t.get("entities", {})
            hashtags = entities.get("hashtags", [])
            for h in hashtags:
                tag = h.get("tag")
                if not tag:
                    continue
                try:
                    cur.execute("""
                        INSERT INTO hashtags (tweet_id, tag)
                        VALUES (%s,%s)
                        ON CONFLICT (tweet_id, tag) DO NOTHING
                    """, (tid, tag.lower()))
                except Exception:
                    pass

            # tweet_topics map
            cur.execute("""
                INSERT INTO tweet_topics (topic_id, tweet_id)
                VALUES (%s,%s)
                ON CONFLICT (topic_id, tweet_id) DO NOTHING
            """, (topic_id, tid))

        conn.commit()
    print("Upserted payload into DB. Topic ID:", topic_id)
    return topic_id

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--query", required=False, default="test")
    ap.add_argument("--max", type=int, default=50)
    ap.add_argument("--from-file", required=False)
    args = ap.parse_args()

    conn = get_conn()
    if args.from_file:
        print("Loading from file:", args.from_file)
        with open(args.from_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        parse_and_upsert(conn, data, args.query)
        return

    if not os.getenv("X_BEARER_TOKEN"):
        raise RuntimeError("X_BEARER_TOKEN is required in env to call the API. Use --from-file to test.")

    print(f"Fetching for query: {args.query}")
    payload = fetch(args.query, max_results=args.max)
    parse_and_upsert(conn, payload, args.query)

if __name__ == "__main__":
    main()
