from urllib.parse import parse_qs, urlparse

import pymysql
from pymongo import MongoClient


def main():
    mysql = pymysql.connect(
        host="localhost",
        user="root",
        password="carlos1999",
        database="acortador_de_enlaces",
        cursorclass=pymysql.cursors.DictCursor,
    )

    cursor = mysql.cursor()
    cursor.execute("SELECT id, short_code, original_url FROM links")
    links = cursor.fetchall()

    mongo = MongoClient("mongodb://127.0.0.1:27017/")
    collection = mongo["acortador_de_enlaces"]["link_images"]

    upserts = 0
    skipped = 0

    for link in links:
        params = parse_qs(urlparse(link["original_url"]).query)
        image_url = params.get("top_gallery_url", [None])[0] or params.get("image_url", [None])[0]

        if not image_url:
            skipped += 1
            continue

        collection.update_one(
            {"link_id": int(link["id"])},
            {
                "$set": {
                    "link_id": int(link["id"]),
                    "short_code": str(link["short_code"]),
                    "url": image_url,
                    "image_url": image_url,
                }
            },
            upsert=True,
        )
        upserts += 1

    print(f"upserts={upserts}, skipped={skipped}")
    mysql.close()


if __name__ == "__main__":
    main()
