"""Rebuild derived indexes on the compact, decompressed SQLite checkpoint.
No data changes. Run once after zstd -d compact.sqlite.zst.
"""
import argparse,sqlite3
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("database");a=p.parse_args()
    with sqlite3.connect(a.database) as b:
        if b.execute("PRAGMA user_version").fetchone()[0]!=2:raise ValueError("Wrong checkpoint schema")
        for name,col in (("text_norm","norm_sha"),("text_cv","cvnss_sha"),("text_plain","plain_sha")):
            b.execute(f"CREATE INDEX IF NOT EXISTS {name} ON text({col})")
        if b.execute("PRAGMA integrity_check").fetchone()[0]!="ok":raise ValueError("Integrity failed")
        if b.execute("PRAGMA foreign_key_check").fetchone():raise ValueError("FK error")
        print("Integrity OK; search indexes restored.")
if __name__=="__main__":main()
