"""A12 static read-only metadata; never launches a renderer."""
from dd_viewer.backend.resources.metadata import inspect_scope


class ResourceService:
    def inspect(self, scope, skel, atlas, textures):
        return inspect_scope(scope, skel, atlas, textures)
