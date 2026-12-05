import sqlite3
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import cartopy.crs as ccrs


class DB_Map:
    def __init__(self, database):
        self.database = str(database)

    def create_user_table(self):
        with sqlite3.connect(self.database) as conn:
            conn.execute("""CREATE TABLE IF NOT EXISTS users_cities (
                user_id INTEGER, city_id TEXT,
                FOREIGN KEY(city_id) REFERENCES cities(id))""")
            conn.execute("""CREATE TABLE IF NOT EXISTS user_settings (
                user_id INTEGER PRIMARY KEY,
                marker_color TEXT NOT NULL DEFAULT 'red')""")

    def get_coordinates(self, city_name):
        with sqlite3.connect(self.database) as conn:
            return conn.execute(
                "SELECT lat, lng FROM cities WHERE LOWER(TRIM(city))=LOWER(TRIM(?)) LIMIT 1",
                (city_name,)).fetchone()

    def add_city(self, user_id, city_name):
        with sqlite3.connect(self.database) as conn:
            row = conn.execute(
                "SELECT id FROM cities WHERE LOWER(TRIM(city))=LOWER(TRIM(?)) LIMIT 1",
                (city_name,)).fetchone()
            if not row:
                return False
            city_id = str(row[0])
            exists = conn.execute(
                "SELECT 1 FROM users_cities WHERE user_id=? AND city_id=?",
                (user_id, city_id)).fetchone()
            if exists:
                return "exists"
            conn.execute("INSERT INTO users_cities (user_id, city_id) VALUES (?, ?)",
                         (user_id, city_id))
            return True

    def select_cities(self, user_id):
        with sqlite3.connect(self.database) as conn:
            rows = conn.execute("""SELECT cities.city FROM users_cities
                JOIN cities ON users_cities.city_id=cities.id
                WHERE users_cities.user_id=? ORDER BY cities.city""",
                (user_id,)).fetchall()
            return [row[0] for row in rows]

    def get_marker_color(self, user_id):
        with sqlite3.connect(self.database) as conn:
            row = conn.execute(
                "SELECT marker_color FROM user_settings WHERE user_id=?",
                (user_id,)).fetchone()
            return row[0] if row else "red"

    def set_marker_color(self, user_id, marker_color):
        marker_color = marker_color.strip()
        if not mcolors.is_color_like(marker_color):
            return False
        with sqlite3.connect(self.database) as conn:
            conn.execute("""INSERT INTO user_settings (user_id, marker_color)
                VALUES (?, ?) ON CONFLICT(user_id)
                DO UPDATE SET marker_color=excluded.marker_color""",
                (user_id, marker_color))
        return True

    def create_graph(self, path, cities, marker_color="red"):
        fig = plt.figure(figsize=(12, 6))
        ax = plt.axes(projection=ccrs.PlateCarree())
        ax.set_global()
        ax.stock_img()
        ax.coastlines()
        for city in cities:
            coords = self.get_coordinates(city)
            if coords:
                lat, lng = coords
                ax.plot(lng, lat, color=marker_color, marker="o",
                        markersize=7, transform=ccrs.PlateCarree())
                ax.text(lng + 2, lat + 2, city, transform=ccrs.PlateCarree())
        ax.set_title("Kaydedilen Şehirler")
        fig.savefig(path, bbox_inches="tight", dpi=150)
        plt.close(fig)
        return path

    def draw_distance(self, city1, city2, path="distance_map.png", marker_color="red"):
        c1, c2 = self.get_coordinates(city1), self.get_coordinates(city2)
        if not c1 or not c2:
            return None
        lat1, lon1 = map(math.radians, c1)
        lat2, lon2 = map(math.radians, c2)
        dlat, dlon = lat2-lat1, lon2-lon1
        a = math.sin(dlat/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin(dlon/2)**2
        a = min(1.0, max(0.0, a))
        distance_km = 6371.0 * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))

        fig = plt.figure(figsize=(12, 6))
        ax = plt.axes(projection=ccrs.PlateCarree())
        ax.set_global()
        ax.stock_img()
        ax.coastlines()
        ax.plot([c1[1], c2[1]], [c1[0], c2[0]], color=marker_color,
                linewidth=2, marker="o", transform=ccrs.Geodetic())
        ax.text(c1[1]+2, c1[0]+2, city1, transform=ccrs.PlateCarree())
        ax.text(c2[1]+2, c2[0]+2, city2, transform=ccrs.PlateCarree())
        ax.set_title(f"{city1} - {city2}: {distance_km:,.1f} km")
        fig.savefig(path, bbox_inches="tight", dpi=150)
        plt.close(fig)
        return distance_km
