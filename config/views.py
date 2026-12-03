from django.conf import settings
from django.http import FileResponse, Http404


def frontend(request):
    index_path = settings.BASE_DIR / "dist" / "index.html"
    if not index_path.is_file():
        raise Http404("The storefront build is missing. Run npm run build.")
    return FileResponse(index_path.open("rb"), content_type="text/html; charset=utf-8")
