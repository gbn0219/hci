import time
from src.hud_interface.Layout import Layout, Widget, LinearLayout, LinearLayoutWidget
from src.hud_interface.request import post_request

def main():
    timestamp = time.time()
    layout = Layout(timestamp=timestamp)
    post_request(layout.get_data())

    # add widget
    time.sleep(2)
    print("Adding NEW_ICON widget")
    widget = Widget(type="Widget", name="NEW_ICON", x=10, y=10, width="1", height="1",
                 visible="true", color="", motion=0)
    layout.append_widget(widget=widget, type="Widget")
    post_request(layout.get_data())

    # modify widget
    time.sleep(2)
    print("Modifying NEW_ICON widget position")
    layout.modify_widget("NEW_ICON", x=11)
    post_request(layout.get_data())
    time.sleep(2)
    print("Modifying NEW_ICON widget size")
    layout.modify_widget("NEW_ICON", width="2", height="2")
    post_request(layout.get_data())
    time.sleep(2)
    print("Modifying NEW_ICON widget color")
    layout.modify_widget("NEW_ICON", color="#0000FF")
    post_request(layout.get_data())

    # delete widget
    time.sleep(2)
    print("Deleting NEW_ICON widget")
    layout.delete_widget("NEW_ICON")
    post_request(layout.get_data())


if __name__ == "__main__":
    main()