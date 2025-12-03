class Widget:
    def __init__(self, type="Widget", name=None, unique_id=None, x=0, y=0, width="1", height="1",
                 visible="true", color="", motion=0):
        if name == None and unique_id == None:
            raise ValueError("Either name or unique_id must be provided for Widget.")
        if name is not None and unique_id is not None:
            raise ValueError("Only one of name or unique_id should be provided for Widget.")
        if unique_id is None:
            self.__data__ = {
                "type": type,
                "name": name,
                "x": x,
                "y": y,
                "width": width,
                "height": height,
                "visible": visible,
                "color": color,
                "motion": motion
            }
        if name is None:
            self.__data__ = {
                "type": type,
                "unique_id": unique_id,
                "x": x,
                "y": y,
                "width": width,
                "height": height,
                "visible": visible,
                "color": color,
                "motion": motion
            }
    
    def get_data(self):
        return self.__data__
    
    def get_name(self):
        return self.__data__.get("name", None)

    def get_unique_id(self):
        return self.__data__.get("unique_id", None)

    def modify_data(self, **kwargs):
        for key, value in kwargs.items():
            if key in self.__data__:
                self.__data__[key] = value
            else:
                raise KeyError(f"Key '{key}' not found in Widget data.")


class LinearLayoutWidget():
    def __init__(self, unique_id=None, width="1", height="match_parent",
                 visible="true", color="", motion=0):
        if unique_id is None:
            raise ValueError("Unique_id must be provided for LinearLayoutWidget.")
        self.__data__ = {
            "unique_id": unique_id,
            "width": width,
            "height": height,
            "visible": visible,
            "color": color,
            "motion": motion
        }
    
    def get_data(self):
        return self.__data__
    
    def get_unique_id(self):
        return self.__data__.get("unique_id", None)

    def modify_data(self, **kwargs):
        for key, value in kwargs.items():
            if key in self.__data__:
                self.__data__[key] = value
            else:
                raise KeyError(f"Key '{key}' not found in LinearLayoutWidget data.")


class LinearLayout():
    def __init__(self, type="LinearLayout", name=None, x=0, y=0, width="warp_content", height="1",
                 orientation="horizontal", widgets: list[LinearLayoutWidget]=[]):
        if name is None:
            raise ValueError("Name must be provided for LinearLayout.")
        self.__data_widgets__ = widgets
        self.__data__ = {
            "type": type,
            "name": name,
            "x": x,
            "y": y,
            "width": width,
            "height": height,
            "orientation": orientation,
            "widgets": self.__data_widgets__
        }

    def get_data(self):
        data = self.__data__.copy()
        data["widgets"] = [widget.get_data() for widget in self.__data_widgets__]
        return data
    
    def get_name(self):
        return self.__data__.get("name", None)

    def get_unique_id(self):
        return None

    def modify_data(self, **kwargs):
        for key, value in kwargs.items():
            if key == "widgets":
                raise KeyError("Use append_widget, delete_widget, or modify_widget methods to modify widgets.")
            elif key in self.__data__:
                self.__data__[key] = value
            else:
                raise KeyError(f"Key '{key}' not found in LinearLayout data.")

    def append_widget(self, widget: LinearLayoutWidget):
        if not isinstance(widget, LinearLayoutWidget):
            raise ValueError("Widget must be an instance of LinearLayoutWidget class.")
        self.__data_widgets__.append(widget)

    def delete_widget(self, unique_id):
        for i, widget in enumerate(self.__data_widgets__):
            if widget.get_unique_id() == unique_id:
                del self.__data_widgets__[i]
                return
        raise ValueError(f"Widget with unique_id '{unique_id}' not found.")
    
    def modify_widget(self, unique_id, **kwargs):
        for widget in self.__data_widgets__:
            if widget.get_unique_id() == unique_id:
                widget.modify_data(**kwargs) 
                return
        raise ValueError(f"Widget with unique_id '{unique_id}' not found.")

class Layout:
    def __init__(self, timestamp=0):
        self.__data_widgets__: list[Widget | LinearLayout] = [
                    Widget(type="Widget", name="Speed",          x=15, y=14, width="2", height="2", visible="true",  color="#00ff00", motion=0),
                    Widget(type="Widget", name="BatteryLife",    x=8 , y=16, width="1", height="1", visible="true",  color="", motion=0),
                    Widget(type="Widget", name="SpeedLimit",     x=11, y=16, width="1", height="1", visible="true",  color="", motion=0),
                    Widget(type="Widget", unique_id="GearD",     x=13, y=16, width="1", height="1", visible="true",  color="", motion=0),
                    Widget(type="Widget", name="Plan",           x=8 , y=12, width="1", height="3", visible="true",  color="", motion=0),
                    Widget(type="Widget", name="Navigation",     x=10, y=13, width="3", height="1", visible="true",  color="", motion=0),
                    Widget(type="Widget", name="EndPoint",       x=10, y=14, width="3", height="1", visible="true",  color="", motion=0),
                    Widget(type="Widget", name="Left",           x=18, y=14, width="1", height="1", visible="false", color="", motion=0),
                    Widget(type="Widget", name="Right",          x=19, y=14, width="1", height="1", visible="false", color="", motion=0),
                    Widget(type="Widget", name="IndicatorLight", x=20, y=14, width="5", height="1", visible="false", color="", motion=0),
                    Widget(type="Widget", name="WarningLight",   x=18, y=16, width="7", height="1", visible="false", color="", motion=0),
                    LinearLayout(type="LinearLayout", name="WarningLight", x=18, y=16, width="warp_content", height="1", orientation="horizontal",
                                widgets=[
                                    LinearLayoutWidget(unique_id="TirePressureWarning", width="1", height="match_parent", visible="true", color="", motion=0),
                                    LinearLayoutWidget(unique_id="BatteryFault",        width="1", height="match_parent", visible="true", color="", motion=0),
                                    LinearLayoutWidget(unique_id="PowerFault",          width="1", height="match_parent", visible="true", color="", motion=0),
                                    LinearLayoutWidget(unique_id="NoSeatBelts",         width="1", height="match_parent", visible="true", color="", motion=0),
                                    LinearLayoutWidget(unique_id="BrakeFault",          width="1", height="match_parent", visible="true", color="", motion=0),
                                    LinearLayoutWidget(unique_id="CollisionWarning",    width="1", height="match_parent", visible="true", color="", motion=0),
                                    LinearLayoutWidget(unique_id="ICAFault",            width="1", height="match_parent", visible="true", color="", motion=0),
                                ])]
        self.__data__ = {
            "timestamp": timestamp,
            "channel": "HUD",
            "GridLayout": {
                "row-num": 18,
                "col-num": 32,
                "row-height": 60,
                "col-width": 60,
                "margin": [0, 0],
                "vertical-compact": "false",
                "horizontal-compact": "false",
                "widgets": self.__data_widgets__
            }
        }
    
    def get_data(self):
        data = self.__data__.copy()
        data["GridLayout"]["widgets"] = [widget.get_data() for widget in self.__data_widgets__]
        return data
    
    def append_widget(self, widget, type="Widget"):
        if type not in ["Widget", "LinearLayout"]:
            raise ValueError("Type must be either 'Widget' or 'LinearLayout'.")
        if type == "Widget":
            if not isinstance(widget, Widget):
                raise ValueError("Widget must be an instance of Widget class.")
        if type == "LinearLayout":
            if not isinstance(widget, LinearLayout):
                raise ValueError("Widget must be an instance of LinearLayout class.")
        self.__data_widgets__.append(widget)

    def delete_widget(self, widget_name):
        for i, widget in enumerate(self.__data_widgets__):
            if widget.get_name() == widget_name or widget.get_unique_id() == widget_name:
                del self.__data_widgets__[i]
                return
        raise ValueError(f"Widget with name or unique_id '{widget_name}' not found.")

    def modify_widget(self, widget_name, **kwargs):
        for widget in self.__data_widgets__:
            if widget.get_name() == widget_name or widget.get_unique_id() == widget_name:
                widget.modify_data(**kwargs)
                return
        raise ValueError(f"Widget with name or unique_id '{widget_name}' not found.")