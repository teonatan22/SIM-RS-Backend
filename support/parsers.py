from rest_framework.parsers import BaseParser


class PlainTextParser(BaseParser):
    """
    Minimal parser to accept text/plain payloads in DRF viewsets.
    """

    media_type = "text/plain"
    charset = "utf-8"

    def parse(self, stream, media_type=None, parser_context=None):
        data = stream.read()
        if isinstance(data, bytes):
            return data.decode(self.charset)
        return data


