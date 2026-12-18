"""UI-only navigation and sidebar state. No persistent settings."""
from dd_viewer.shared.contracts.navigation import NavigationService


class NavigationState:
    def __init__(self,service: NavigationService):
        self.service=service
        self.active_route="home"
        self.history=[]
        self.manual_collapsed=False
        self.auto_collapsed=False
        self.pinned=set()
        self.hover=None
        self.suppressed=None

    @property
    def collapsed(self):
        return self.manual_collapsed or self.auto_collapsed

    def set_width(self,width):
        self.auto_collapsed=width<1000
        if self.collapsed:
            self.hover=None

    def toggle_manual(self):
        self.manual_collapsed=not self.manual_collapsed
        if self.collapsed:
            self.hover=None

    def toggle_group(self,key):
        if self.collapsed:
            return False
        if key in self.pinned:
            self.pinned.remove(key)
            self.suppressed=key
            if self.hover==key:
                self.hover=None
        else:
            self.pinned.add(key)
            if self.hover==key:
                self.hover=None
        return True

    def enter(self,key):
        if not self.collapsed and key not in self.pinned and key!=self.suppressed:
            self.hover=key
        elif self.hover!=key:
            self.hover=None

    def leave(self,key):
        if self.hover==key:
            self.hover=None
        if self.suppressed==key:
            self.suppressed=None

    def expanded(self,key):
        return not self.collapsed and (key in self.pinned or self.hover==key)

    def navigate(self,route_id):
        resolution=self.service.resolve_menu(route_id)
        if resolution.supported and route_id!=self.active_route:
            self.history=(self.history+[self.active_route])[-100:]
            self.active_route=route_id
        return resolution

    def back(self):
        if self.history:
            route=self.service.resolve_menu(self.history[-1])
            if route.supported:
                self.active_route=self.history.pop()
                return route
        return None
