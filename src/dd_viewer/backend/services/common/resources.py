"""A12 static read-only metadata; never launches a renderer."""
from dd_viewer.backend.resources.metadata import inspect_scope
from dd_viewer.backend.resources.hero_images import resolve,compose_standing,preview_skin_asset,inspect_skin_spine,exact_png
from dd_viewer.shared.models.hero_images import MAX_IMAGE_BYTES


class ResourceService:
    def __init__(self):
        self._standing={}       # finished standing pictures, see compose_standing

    def standing_picture(self,layers):
        return compose_standing(layers,cache=self._standing)

    def resolve_hero_images(self,scope,record,inventory,*,complete,budget,roster_mode='metadata'):
        return resolve(scope,record,inventory,complete=complete,budget=budget,roster_mode=roster_mode)

    def preview_skin_asset(self,scope,candidate,file,observation):
        return preview_skin_asset(scope,candidate,file,observation)

    def inspect_skin_spine(self,scope,candidate,file,*,cancelled):
        return inspect_skin_spine(scope,candidate,file,cancelled=cancelled)

    def preview_png(self,scope,entry,observation):
        """Bounded exact PNG bytes of one committed file (resource browser)."""
        return exact_png(scope,entry.ref,observation,role="RESOURCE",budget=[MAX_IMAGE_BYTES],size_bytes=entry.size_bytes)

    def inspect(self, scope, skel, atlas, textures):
        return inspect_scope(scope, skel, atlas, textures)
