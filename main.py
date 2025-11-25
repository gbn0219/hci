import time
from src.Layout import Layout, Widget, LinearLayout, LinearLayoutWidget
from src.request import post_request

def main():
    timestamp = time.time()
    layout = Layout(timestamp=timestamp)
    post_request(layout.get_data())

    # add widget
    time.sleep(5)
    print("Adding NEW_ICON widget")
    widget = Widget(type="Widget", name="NEW_ICON", x=10, y=10, width="1", height="1",
                 visible="true", color="", motion=0)
    layout.append_widget(widget=widget, type="Widget")
    post_request(layout.get_data())

    # add linear layout with widget
    time.sleep(5)
    print("Adding NEW_LL linear layout")
    linear_layout = LinearLayout(type="LinearLayout", name="NEW_LL", x=15, y=5, width="warp_content", height="1", orientation="horizontal",
                                widgets=[
                                    LinearLayoutWidget(unique_id="LLW1", width="1", height="match_parent", visible="true", color="", motion=0),
                                    LinearLayoutWidget(unique_id="LLW2", width="1", height="match_parent", visible="true", color="", motion=0),
                                    LinearLayoutWidget(unique_id="LLW3", width="1", height="match_parent", visible="true", color="", motion=0)])
    layout.append_widget(widget=linear_layout, type="LinearLayout")
    post_request(layout.get_data())

    # modify widget
    time.sleep(5)
    print("Modifying NEW_ICON widget position")
    layout.modify_widget("NEW_ICON", x=11)
    post_request(layout.get_data())

    # modify linear layout
    time.sleep(5)
    print("Modifying NEW_LL linear layout")
    layout.modify_widget("NEW_LL", x=16)
    post_request(layout.get_data())

    # delete widget
    time.sleep(5)
    print("Deleting NEW_ICON widget")
    layout.delete_widget("NEW_ICON")
    post_request(layout.get_data())

    # delete linear layout
    time.sleep(5)
    print("Deleting NEW_LL linear layout")
    layout.delete_widget("NEW_LL")
    post_request(layout.get_data())


if __name__ == "__main__":
    main()