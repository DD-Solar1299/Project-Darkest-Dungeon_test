"""A12 static read-only metadata; never launches a renderer."""
from dd_viewer.backend.resources.metadata import inspect_scope
from dd_viewer.backend.resources.hero_images import resolve,preview_skin_asset,inspect_skin_spine


class ResourceService:
    def resolve_hero_images(self,scope,record,inventory,*,complete,budget,roster_mode='metadata'):
        return resolve(scope,record,inventory,complete=complete,budget=budget,roster_mode=roster_mode)

    def preview_skin_asset(self,scope,candidate,file,observation):
        return preview_skin_asset(scope,candidate,file,observation)

    def inspect_skin_spine(self,scope,candidate,file,*,cancelled):
        return inspect_skin_spine(scope,candidate,file,cancelled=cancelled)

    def inspect(self, scope, skel, atlas, textures):
        return inspect_scope(scope, skel, atlas, textures)
