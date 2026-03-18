from datetime import datetime
import re
import unicodedata
from urllib.parse import urlparse

from pymongo.errors import PyMongoError
from pymysql.err import MySQLError

from src.config.mongo_connection import get_mongo_connection
from src.config.mysql_connection import get_mysql_connection


class LinksModel:
    SHORT_CODE_MAX_LEN = 120

    @staticmethod
    def _is_valid_url(url):
        parsed = urlparse(url)
        return parsed.scheme in ("http", "https") and bool(parsed.netloc)

    @staticmethod
    def _slug_from_description(descripcion):
        normalized = unicodedata.normalize("NFKD", descripcion or "")
        ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
        ascii_text = ascii_text.lower()
        ascii_text = re.sub(r"[^a-z0-9\s-]", " ", ascii_text)
        words = [word for word in re.split(r"[\s-]+", ascii_text) if word]

        if not words:
            return "enlace"

        # Keep short URLs readable using 2 words from description.
        base_code = "-".join(words[:2]).strip("-")
        return base_code[: LinksModel.SHORT_CODE_MAX_LEN].strip("-") or "enlace"

    @staticmethod
    def _with_suffix(base_code, suffix):
        suffix_text = f"-{suffix}"
        max_base_len = LinksModel.SHORT_CODE_MAX_LEN - len(suffix_text)
        trimmed = base_code[:max(1, max_base_len)].strip("-") or "enlace"
        return f"{trimmed}{suffix_text}"

    @staticmethod
    def _build_unique_short_code(cursor, descripcion, link_id=None):
        base_code = LinksModel._slug_from_description(descripcion)
        candidate = base_code
        suffix = 2

        while True:
            if link_id is None:
                cursor.execute(
                    "SELECT id FROM links WHERE short_code = %s LIMIT 1",
                    (candidate,),
                )
            else:
                cursor.execute(
                    "SELECT id FROM links WHERE short_code = %s AND id <> %s LIMIT 1",
                    (candidate, link_id),
                )

            if not cursor.fetchone():
                return candidate

            candidate = LinksModel._with_suffix(base_code, suffix)
            suffix += 1

    @staticmethod
    def _sync_short_codes(cursor):
        cursor.execute("SELECT id, descripcion, short_code FROM links ORDER BY id ASC")
        rows = cursor.fetchall()

        updates = []
        used_codes = set()
        mongo_updates = []

        for row in rows:
            link_id = int(row["id"])
            base_code = LinksModel._slug_from_description(row.get("descripcion"))
            expected_code = base_code
            collision_suffix = 2

            if expected_code in used_codes:
                expected_code = LinksModel._with_suffix(base_code, collision_suffix)
                collision_suffix += 1

            while expected_code in used_codes:
                expected_code = LinksModel._with_suffix(base_code, collision_suffix)
                collision_suffix += 1

            current_code = (row.get("short_code") or "").strip()

            used_codes.add(expected_code)

            if current_code != expected_code:
                updates.append((expected_code, link_id))
                mongo_updates.append((link_id, expected_code))

        if updates:
            # Two-step update avoids unique collisions while swapping old/new values.
            tmp_updates = [(f"tmp-sync-{link_id}", link_id) for _, link_id in updates]
            cursor.executemany("UPDATE links SET short_code = %s WHERE id = %s", tmp_updates)
            cursor.executemany("UPDATE links SET short_code = %s WHERE id = %s", updates)

        if mongo_updates:
            try:
                db = get_mongo_connection()
                for link_id, short_code in mongo_updates:
                    db.link_images.update_one(
                        {"link_id": int(link_id)},
                        {"$set": {"short_code": short_code, "updated_at": datetime.utcnow()}},
                    )
            except PyMongoError:
                pass

        return bool(updates)

    @staticmethod
    def _ensure_links_table(cursor):
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS links (
                id INT AUTO_INCREMENT PRIMARY KEY,
                original_url VARCHAR(2048) NOT NULL,
                descripcion VARCHAR(255) NOT NULL,
                short_code VARCHAR(120) NOT NULL UNIQUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        cursor.execute("SHOW COLUMNS FROM links LIKE 'short_code'")
        short_code_col = cursor.fetchone()
        if short_code_col:
            col_type = (short_code_col.get("Type") or "").lower()
            size_match = re.search(r"varchar\((\d+)\)", col_type)
            size = int(size_match.group(1)) if size_match else 0

            if size < 120:
                cursor.execute(
                    "ALTER TABLE links MODIFY short_code VARCHAR(120) NOT NULL UNIQUE"
                )

    @staticmethod
    def _save_image_metadata(link_id, short_code, image_url):
        if not image_url:
            return

        try:
            db = get_mongo_connection()
            db.link_images.update_one(
                {"link_id": int(link_id)},
                {
                    "$set": {
                        "link_id": int(link_id),
                        "short_code": short_code,
                        "url": image_url,
                        "image_url": image_url,
                        "updated_at": datetime.utcnow(),
                    }
                },
                upsert=True,
            )
        except PyMongoError:
            return

    @staticmethod
    def _get_image_map():
        try:
            db = get_mongo_connection()
            rows = db.link_images.find(
                {},
                {
                    "_id": 0,
                    "link_id": 1,
                    "short_code": 1,
                    "url": 1,
                    "image_url": 1,
                },
            )

            image_map = {}
            for row in rows:
                link_id = row.get("link_id")
                image_url = row.get("url") or row.get("image_url")
                if link_id and image_url:
                    image_map[int(link_id)] = image_url

            return image_map
        except PyMongoError:
            return {}

    @staticmethod
    def create_link(original_url, image_url, descripcion):
        original_url = (original_url or "").strip()
        image_url = (image_url or "").strip()
        descripcion = (descripcion or "").strip()

        if not original_url or not image_url or not descripcion:
            return {
                "ok": False,
                "error": "Todos los campos son obligatorios.",
            }

        if not LinksModel._is_valid_url(original_url):
            return {
                "ok": False,
                "error": "La URL original no es valida.",
            }

        if not LinksModel._is_valid_url(image_url):
            return {
                "ok": False,
                "error": "La URL de imagen no es valida.",
            }

        connection = get_mysql_connection()

        try:
            cursor = connection.cursor()
            LinksModel._ensure_links_table(cursor)
            if LinksModel._sync_short_codes(cursor):
                connection.commit()

            cursor.execute(
                """
                INSERT INTO links (original_url, descripcion, short_code)
                VALUES (%s, %s, %s)
                """,
                (
                    original_url,
                    descripcion,
                    LinksModel._build_unique_short_code(cursor, descripcion),
                ),
            )
            link_id = cursor.lastrowid
            cursor.execute("SELECT short_code FROM links WHERE id = %s", (link_id,))
            short_code_row = cursor.fetchone() or {}
            short_code = short_code_row.get("short_code", "enlace")
            connection.commit()

            LinksModel._save_image_metadata(link_id, short_code, image_url)

            return {
                "ok": True,
                "data": {
                    "id": link_id,
                    "original_url": original_url,
                    "image_url": image_url,
                    "descripcion": descripcion,
                    "short_code": short_code,
                },
            }
        except MySQLError:
            connection.rollback()
            return {
                "ok": False,
                "error": "No se pudo guardar el enlace. Revisa la conexion a MySQL.",
            }
        finally:
            connection.close()

    @staticmethod
    def list_links():
        connection = get_mysql_connection()

        try:
            cursor = connection.cursor()
            LinksModel._ensure_links_table(cursor)
            if LinksModel._sync_short_codes(cursor):
                connection.commit()

            cursor.execute(
                """
                SELECT id, original_url, descripcion, short_code, created_at
                FROM links
                ORDER BY id DESC
                """
            )
            links = cursor.fetchall()

            image_map = LinksModel._get_image_map()
            for link in links:
                link["image_url"] = image_map.get(link["id"], "")

            return links
        except MySQLError:
            return []
        finally:
            connection.close()

    @staticmethod
    def resolve_short_code(short_code):
        connection = get_mysql_connection()

        try:
            cursor = connection.cursor()
            LinksModel._ensure_links_table(cursor)
            if LinksModel._sync_short_codes(cursor):
                connection.commit()

            cursor.execute(
                "SELECT original_url FROM links WHERE short_code = %s",
                (short_code,),
            )
            row = cursor.fetchone()
            return row["original_url"] if row else None
        except MySQLError:
            return None
        finally:
            connection.close()
