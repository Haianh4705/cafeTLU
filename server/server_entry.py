import os
import sys
from pathlib import Path


def main():
    server_dir = Path(__file__).resolve().parent
    if str(server_dir) not in sys.path:
        sys.path.insert(0, str(server_dir))
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

    import django
    from django.core.management import call_command

    try:
        django.setup()
        call_command("migrate", interactive=False, verbosity=0)
    except Exception as exc:
        print(f"Loi khoi dong CafeTLU Server: {exc}", flush=True)
        print("Kiem tra tep .env va dam bao MySQL dang chay.", flush=True)
        if getattr(sys, "frozen", False):
            try:
                input("Nhan Enter de dong cua so...")
            except EOFError:
                pass
        raise SystemExit(1) from exc

    from config.wsgi import application
    from waitress import serve

    host = os.environ.get("CAFETLU_HOST", "127.0.0.1")
    port = int(os.environ.get("CAFETLU_PORT", "8000"))
    print(f"CafeTLU Server chay tai http://{host}:{port}", flush=True)
    serve(application, host=host, port=port, threads=4)


if __name__ == "__main__":
    main()
