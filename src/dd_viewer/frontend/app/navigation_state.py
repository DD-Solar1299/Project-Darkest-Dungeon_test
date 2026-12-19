"""UI-only navigation and sidebar state. No persistent settings."""
from dd_viewer.shared.contracts.navigation import NavigationService


class NavigationState:
    def __init__(self,service: NavigationService):
        self.service=service
        self.active_route="home"
        self.history=[]
        self.contexts=[]
        self.forward_history=[]
        self.restored_context=None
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

    def navigate(self,route_id,context=None):
        resolution=self.service.resolve_menu(route_id)
        if resolution.supported and route_id!=self.active_route:
            self.history=(self.history+[self.active_route])[-100:]
            self.contexts=(self.contexts+[context])[-100:]
            self.forward_history=[]
            self.active_route=route_id
        return resolution

    def back(self):
        self.restored_context=None
        while self.history:
            key=self.history.pop()
            context=self.contexts.pop() if self.contexts else None
            route=self.service.resolve_menu(key)
            if route.supported:
                self.forward_history=(self.forward_history+[self.active_route])[-100:]
                self.active_route=key
                self.restored_context=context
                return route
        return None

    def forward(self):
        # Forward re-enters routes left by back(); return context is not replayed.
        self.restored_context=None
        while self.forward_history:
            key=self.forward_history.pop()
            route=self.service.resolve_menu(key)
            if route.supported:
                self.history=(self.history+[self.active_route])[-100:]
                self.contexts=(self.contexts+[None])[-100:]
                self.active_route=key
                return route
        return None
