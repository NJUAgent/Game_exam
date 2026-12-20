# gamedojo-files

Files-only image. Build locally with `python scripts/files_image.py build gamedojo-files`. The pinned image is not published by this local integration.

The GameDojo engine bundle (bossbench source + `environments/games/web/**`) is fetched at task-image build time from pinned sources (GitHub commit + Hugging Face revision) and is not part of this files-only image.
