# Twitter Postgres Web Scraping & Querying Project

## Overview
This project demonstrates fetching tweets from X (formerly Twitter) API, storing them in a PostgreSQL database, and querying them through a Flask web interface.

**Objectives:**
- Fetch tweets on a specific topic using the X API.  
- Extract fields such as `tweet_id`, `user_id`, `content`, `hashtags`, `created_at`.  
- Store tweets in PostgreSQL with a normalized schema.  
- Build a Flask web app with a form to query and display tweets dynamically.

## Project Structure
project/
│
├── app.py ← main Flask app
├── requirements.txt ← Python dependencies
├── .env / .env.example ← API keys & DB credentials
│
├── db/
│ ├── create_schema.sql ← PostgreSQL schema definitions
│ ├── models.py ← ORM models (SQLAlchemy optional)
│
├── ingest/
│ ├── fetch_and_load.py ← fetch tweets via X API and load into DB
│
└── web/
├── templates/
│ └── index.html ← Flask Jinja2 template

## Setup Instructions
Clone the repository:**
```bash
git clone <repository_url>
cd project

## Create Python virtual environment:

python -m venv venv
source venv/bin/activate   # Linux/Mac
venv\Scripts\activate      # Windows

Install dependencies:

pip install -r requirements.txt


Configure environment variables:

Copy .env.example to .env and add your credentials:

TWITTER_API_KEY=<your_key>
TWITTER_API_SECRET=<your_secret>
DATABASE_URL=postgresql://username:password@localhost:5432/twitter_db

Setup PostgreSQL database:

CREATE DATABASE twitter_db;

psql -U <username> -d twitter_db -f db/create_schema.sql

Usage

Ingest tweets:

python ingest/fetch_and_load.py


Fetches tweets from X API and stores them in PostgreSQL.

Run Flask web app:

python app.py
