"""Surfshark UIA matching and guarded clicks on live labels; no private API."""
from time import monotonic
import re
from rosense.commands.parser import CommandError, normal


RESULT_TYPES = {'Button', 'ListItem', 'DataItem', 'Text', 'Custom', 'Group', 'Pane'}


def bounds(item):
    """UI Automation reports physical screen coordinates, including negative ones."""
    try:
        rect = item.rectangle()
        values = (rect.left, rect.top, rect.right, rect.bottom)
        if all(type(value) is int for value in values) and rect.right > rect.left and rect.bottom > rect.top:
            return values
    except Exception:
        pass
    return None


def label_matches(item, requested):
    # Country/city rows may expose one multiline name or separate text children.
    # Do not substring-match Denver against other cities or a favorite action.
    name = item.window_text()
    return isinstance(name, str) and any(normal(part) == normal(requested)
        for part in re.split(r'[\r\n\t,|•]+', name))


def choose_location(items, requested, search=None):
    """Resolve a unique result, excluding the search field and right-side status."""
    search_box = bounds(search) if search is not None else None
    matches = []
    for item in items:
        role = getattr(getattr(item, 'element_info', None), 'control_type', None)
        if isinstance(role, str) and role not in RESULT_TYPES:
            continue
        if not label_matches(item, requested):
            continue
        box = bounds(item)
        if search_box and box:
            # The result name belongs below the search box in its column. A row
            # can be wider than search; its name area must overlap that column.
            if box[1] < search_box[3] or box[2] <= search_box[0] or box[0] >= search_box[2]:
                continue
        if all(item is not previous for previous in matches):
            matches.append(item)
    # Drop composite row wrappers when the same city has a narrower child label.
    leaves = []
    for item in matches:
        outer = bounds(item)
        if outer and any((inner := bounds(other)) is not None and inner != outer
                        and outer[0] <= inner[0] and outer[1] <= inner[1]
                        and outer[2] >= inner[2] and outer[3] >= inner[3]
                        for other in matches if other is not item):
            continue
        # Multiple wrappers with the same exact screen box describe one label.
        if outer and any(bounds(previous) == outer for previous in leaves):
            continue
        leaves.append(item)
    if len(leaves) != 1:
        raise CommandError('Surfshark location was not found uniquely. Use its exact displayed city/country name or a location alias.')
    return leaves[0]


def wait_for_location(app, requested, search, window, desktop):
    # Search results can arrive after the text field has accepted its value.
    end = monotonic()+3
    last_error = None
    while monotonic() < end:
        desktop.guard(window)
        items = [item for item in app.descendants() if available(item)]
        try:
            return choose_location(items, requested, search)
        except CommandError as error:
            last_error = error
            desktop.wait(.15)
    raise last_error or CommandError('Surfshark search results did not arrive.')


def activate_location(location, app, search, window, desktop):
    desktop.guard(window)
    # Prefer the exact label's native action. A generic wrapper.invoke method
    # alone does not establish that its UIA Invoke pattern actually exists.
    try:
        invoke = location.iface_invoke
    except Exception:
        invoke = None
    if invoke is not None:
        location.invoke()
        return
    box, app_box, search_box = bounds(location), bounds(app), bounds(search)
    if not box or not app_box or not search_box:
        raise CommandError('Surfshark result has no usable accessible action or label bounds. Click its city row manually.')
    # Click the name area only, away from row-end favorite/signal controls.
    left, right = max(box[0], app_box[0], search_box[0]), min(box[2], app_box[2], search_box[2])
    top, bottom = max(box[1], app_box[1], search_box[3]), min(box[3], app_box[3])
    if right <= left or bottom <= top or not available(location):
        raise CommandError('Surfshark city label is no longer visible in the search results.')
    try:
        desktop.input.click_at((left+right)//2, (top+bottom)//2, window[0],
                               lambda: desktop.guard(window))
    except OSError as error:
        raise CommandError('Surfshark city-row click stopped: '+str(error)) from error


def available(item):
    return item.is_visible() and item.is_enabled()


def read_state(app, search=None):
    status_labels, labels = set(), set()
    search_box = bounds(search) if search is not None else None
    for item in app.descendants(control_type='Text'):
        if not item.is_visible():
            continue
        label = normal(item.window_text()).rstrip('.')
        status_labels.add(label)
        box = bounds(item)
        in_results = (search is not None and (not search_box or not box or
                      (box[1] >= search_box[3] and box[0] < search_box[2]
                       and box[2] > search_box[0])))
        # A city still shown in the search results is not evidence that the VPN
        # connected there. Keep explicit "Connected to ..." status statements.
        if not in_results or label.startswith('connected to '):
            labels.add(label)
    connected = any(label == 'connected' or label.startswith('connected to ') for label in status_labels)
    disconnected = bool(status_labels & {'not connected', 'disconnected'})
    return ('connected' if connected and not disconnected else
            'disconnected' if disconnected and not connected else 'unknown'), labels


def location_shown(labels, wanted):
    wanted = normal(wanted)
    for label in labels:
        label = normal(label).removeprefix('connected to ')
        if wanted == label or wanted in re.split(r'\s*[-–—|,]\s*', label):
            return True
    return False


def location_search(app, window, desktop):
    def edits():
        result = []
        for item in app.descendants(control_type='Edit'):
            fields = (item.element_info.name, item.element_info.automation_id)
            if available(item) and any(isinstance(field, str) and 'search' in normal(field) for field in fields):
                result.append(item)
        return result
    found = edits()
    if len(found) == 1:
        return found[0]
    if not found:
        # Some versions first require their explicitly named Locations page.
        locations = [item for item in app.descendants()
                     if item.element_info.control_type in ('Button', 'TabItem')
                     and normal(item.window_text()) == 'locations' and available(item)]
        if len(locations) == 1:
            desktop.guard(window)
            if locations[0].element_info.control_type == 'TabItem':
                locations[0].select()
            else:
                locations[0].invoke()
            desktop.wait(.4)
            found = edits()
    if len(found) != 1:
        raise CommandError('Surfshark location search is not accessible. Try “Connect Surfshark” for its configured Quick-connect, or connect manually.')
    return found[0]


def run(command, window, desktop):
    try:
        import pythoncom
        pythoncom.CoInitialize()
        try:
            from pywinauto import Desktop
            app = Desktop(backend='uia').window(handle=window[0]).wrapper_object()
            desktop.guard(window)
            search = None
            # Scope any physical fallback to the exact visible location label.
            if command.action == 'vpn_disconnect':
                buttons = [item for item in app.descendants(control_type='Button')
                           if normal(item.window_text()) == 'disconnect' and available(item)]
                if len(buttons) != 1:
                    raise CommandError('Could not identify Surfshark’s Disconnect button. No action was taken.')
                desktop.guard(window)
                buttons[0].invoke()
                wanted = None
            elif command.action == 'vpn_quick_connect':
                state, unused = read_state(app)
                if state == 'connected':
                    return 'Surfshark already reports connected. No location change requested.'
                buttons = [item for item in app.descendants(control_type='Button')
                           if normal(item.window_text()).replace('-', ' ').replace('‑', ' ') in
                           ('quick connect', 'quickconnect', 'connect') and available(item)]
                if len(buttons) != 1:
                    raise CommandError('Surfshark’s Quick-connect button is not uniquely accessible. Use its own Quick-connect button manually.')
                desktop.guard(window)
                buttons[0].invoke()
                wanted = None
            else:
                wanted = desktop.settings['vpn_locations'].get(normal(command.argument), command.argument)
                search = location_search(app, window, desktop)
                desktop.guard(window)
                search.set_edit_text(wanted)
                location = wait_for_location(app, wanted, search, window, desktop)
                activate_location(location, app, search, window, desktop)
            deadline = monotonic()+12
            while monotonic() < deadline:
                desktop.guard(window)
                # Read exposed status labels; never infer success from having clicked.
                state, labels = read_state(app, search)
                if wanted and state == 'connected' and location_shown(labels, wanted):
                    return 'Surfshark reports connected to the requested location.'
                if command.action == 'vpn_quick_connect' and state == 'connected':
                    return 'Surfshark reports connected using Quick-connect. Check its displayed location.'
                if command.action == 'vpn_disconnect' and state == 'disconnected':
                    return 'Surfshark reports disconnected.'
                desktop.wait(.25)
            raise CommandError('Surfshark action requested, but the final VPN state could not be verified. Check Surfshark.')
        finally:
            pythoncom.CoUninitialize()
    except ImportError as error:
        raise CommandError('Run Setup.bat to install the Windows app-control dependency.') from error
    except CommandError:
        raise
    except Exception as error:
        raise CommandError('Surfshark’s accessible controls did not match this adapter. Check the app; no further actions will run.') from error
