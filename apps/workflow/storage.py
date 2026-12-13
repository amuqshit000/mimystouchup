from django.core.files.storage import storages


def private_storage():
    """Customer uploads. Configured as STORAGES['private']: a folder outside MEDIA_ROOT that is
    never served directly. Files are only returned by the access-checked photo view."""
    return storages["private"]
