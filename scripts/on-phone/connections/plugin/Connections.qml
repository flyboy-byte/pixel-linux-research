// SPDX-License-Identifier: MIT
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.Commons
import qs.Commons as Commons
import qs.Ui
import "ConnectionsModel.js" as Model
import "Readable.js" as Readable

// The Connections page: Wi-Fi, mobile and Bluetooth with their switches, the mobile data limit, and the services behind
// them with a way to start one again. Everything goes through phone-connections; the network lists and the APN stay on
// their own pages, one tap away. The window and the pieces at the end follow omamobile.mobilenetwork's page.
//   omarchy-shell shell summon phone.connections '{}'
Item {
  id: root

  property var shell: null
  property var manifest: null
  property bool opened: false
  property var status: null
  property string busy: ""      // the request that is running, "verb value"
  property string message: ""
  property var optimistic: ({}) // switches flip at once and settle on the next read

  readonly property var mobile: status ? status.mobile : null
  readonly property var limit: status ? status.limit : null
  readonly property var head: Model.headline(status)
  readonly property int touchSize: Math.max(44, Style.space(48))
  readonly property color foreground: Commons.Color.popups.text
  readonly property string pluginId: (manifest && manifest.id) || "phone.connections"

  function open(payloadJson) { opened = true; message = ""; optimistic = ({}); refresh() }
  function close() { opened = false }
  function dismiss() {
    if (root.shell && typeof root.shell.hide === "function") root.shell.hide(root.pluginId)
    else root.close()
  }
  function goTo(plugin, payload) {
    dismiss()
    Quickshell.execDetached(["omarchy-shell", "shell", "summon", plugin, payload])
  }
  // `shell call phone.connections snapshot ''`: states only, no network names
  function snapshot() {
    return JSON.stringify({ opened: opened, headline: head.text, busy: busy, message: message,
                            services: status ? status.services.map(function(s) { return s.name + ":" + s.state }) : [] })
  }

  function refresh() { if (!statusProc.running) statusProc.running = true }
  function value(name, actual) { return optimistic[name] !== undefined ? optimistic[name] : actual }
  function act(verb, v, failed) {
    if (actionProc.running) return
    if (v === "on" || v === "off") { var next = Object.assign({}, optimistic); next[verb] = v === "on"; optimistic = next }
    busy = verb + " " + v
    message = ""
    actionProc.failed = failed
    actionProc.command = Model.argv(verb, v)
    actionProc.running = true
  }

  Process {
    id: statusProc
    command: ["phone-connections", "status"]
    stdout: StdioCollector { id: statusOut; waitForEnd: true }
    onExited: {
      var s = Model.parse(statusOut.text)
      if (s) root.status = s
      if (!actionProc.running) root.optimistic = ({})
    }
  }
  Process {
    id: actionProc
    property string failed: ""
    onExited: function(code) {
      root.busy = ""
      root.message = code === 0 ? "" : actionProc.failed
      root.refresh()
    }
  }
  Timer { interval: 3000; running: root.opened; repeat: true; onTriggered: root.refresh() }

  property real reveal: opened ? 1 : 0
  Behavior on reveal { NumberAnimation { duration: Style.duration(200); easing.type: Easing.OutCubic } }

  PanelWindow {
    visible: root.opened || root.reveal > 0
    anchors { top: true; bottom: true; left: true; right: true }
    exclusionMode: ExclusionMode.Normal
    color: "transparent"
    WlrLayershell.namespace: "phone-connections"
    WlrLayershell.layer: WlrLayer.Top
    WlrLayershell.keyboardFocus: root.opened ? WlrKeyboardFocus.OnDemand : WlrKeyboardFocus.None

    Rectangle { anchors.fill: parent; color: Commons.Color.menu.scrim; opacity: root.reveal }
    MouseArea { anchors.fill: parent; onClicked: root.dismiss() }

    BorderSurface {
      id: card
      x: Style.gapsOut
      width: parent.width - Style.gapsOut * 2
      height: parent.height - Style.gapsOut * 2
      y: Style.gapsOut + Math.round((1 - root.reveal) * Style.space(60))
      opacity: root.reveal
      color: Commons.Color.popups.background
      borderSpec: Border.surfaceSpec("popups", "border", Commons.Color.popups.border, Math.max(1, Style.space(2)))
      radius: Style.cornerRadius
      padding: Style.spacing.panelPadding
      focus: root.opened
      Keys.onEscapePressed: root.dismiss()
      MouseArea { anchors.fill: parent }

      Item {
        anchors.fill: parent
        anchors.topMargin: card.contentTopInset
        anchors.rightMargin: card.contentRightInset
        anchors.bottomMargin: card.contentBottomInset
        anchors.leftMargin: card.contentLeftInset

        Item {
          id: headerRow
          anchors { top: parent.top; left: parent.left; right: parent.right }
          height: root.touchSize
          PageText {
            anchors { left: parent.left; right: closeButton.left; verticalCenter: parent.verticalCenter }
            text: "Connections"; font.pixelSize: Style.font.title; font.bold: true
          }
          GlyphTap { id: closeButton; anchors.right: parent.right; glyph: "\u{f0156}"; onTapped: root.dismiss() }
        }

        Flickable {
          id: flick
          anchors { top: headerRow.bottom; topMargin: Style.spacing.md; left: parent.left; right: parent.right; bottom: parent.bottom }
          contentHeight: column.implicitHeight
          clip: true
          boundsBehavior: Flickable.StopAtBounds

          Column {
            id: column
            width: flick.width
            spacing: Style.spacing.lg

            PageText { width: parent.width; text: root.head.text; color: root.head.ok ? root.foreground : Commons.Color.urgent }
            PageText { width: parent.width; visible: text !== ""; text: root.message; color: Commons.Color.urgent }

            SettingRow {
              title: "Wi-Fi"
              note: root.status ? root.status.wifi.text : ""
              enabled: !!root.status && root.status.wifi.present && root.busy === ""
              checked: root.value("wifi", !!root.status && root.status.wifi.on)
              onToggled: root.act("wifi", checked ? "off" : "on", "Wi-Fi didn't change.")
            }
            SheetAction { width: parent.width; label: "Wi-Fi networks"; onTapped: root.goTo("omamobile.quicksettings", '{"page":"wifi"}') }

            SettingRow {
              title: "Bluetooth"
              note: root.status ? root.status.bluetooth.text : ""
              enabled: !!root.status && root.status.bluetooth.present && root.busy === ""
              checked: root.value("bluetooth", !!root.status && root.status.bluetooth.on)
              onToggled: root.act("bluetooth", checked ? "off" : "on", "Bluetooth didn't change.")
            }

            SectionLabel { text: "Mobile" }
            PageText { width: parent.width; text: Model.mobileText(root.mobile) }
            SettingRow {
              title: "Mobile data"
              note: Model.dataText(root.mobile, root.limit)
              enabled: !!root.mobile && root.mobile.running === true && root.busy === ""
              checked: root.value("data", !!root.mobile && !!root.mobile.data && root.mobile.data.enabled === true)
              onToggled: root.act("data", checked ? "off" : "on", "Mobile data didn't change.")
            }
            Rectangle {
              width: parent.width; height: Math.max(6, Style.space(6)); radius: height / 2
              visible: !!root.limit && root.limit.cap_mb > 0
              color: Util.alpha(root.foreground, 0.15)
              Rectangle {
                width: Math.max(parent.height, parent.width * Model.usedPart(root.limit)); height: parent.height; radius: parent.radius
                color: root.limit && root.limit.over ? Commons.Color.urgent : Commons.Color.accent
              }
            }
            PageText { width: parent.width; visible: text !== ""; text: Model.usedText(root.limit); opacity: 0.8 }

            SectionLabel { text: "Speed limit for mobile data" }
            Choices { options: Model.SPEEDS; current: root.limit ? root.limit.rate_kbit : -1; waiting: root.busy !== ""
              onPicked: function(v) { root.act("limit", v, "The speed limit didn't change.") } }
            SectionLabel { text: "Turn mobile data off after, each month" }
            Choices { options: Model.AMOUNTS; current: root.limit ? root.limit.cap_mb : -1; waiting: root.busy !== ""
              onPicked: function(v) { root.act("cap", v, "The monthly amount didn't change.") } }
            SheetAction { width: parent.width; label: "Carrier, roaming and APN"; onTapped: root.goTo("omamobile.mobilenetwork", "{}") }

            SectionLabel { text: "Services" }
            Repeater {
              model: root.status ? root.status.services : []
              delegate: Item {
                id: serviceRow
                required property var modelData
                readonly property bool mine: root.busy === "repair " + modelData.name
                width: column.width
                height: Math.max(root.touchSize, serviceText.implicitHeight + Style.spacing.md)
                Rectangle {
                  id: dot
                  anchors.verticalCenter: parent.verticalCenter
                  width: Style.space(10); height: width; radius: width / 2
                  color: serviceRow.modelData.state === "failed" ? Commons.Color.urgent
                    : serviceRow.modelData.state === "ok" ? Commons.Color.accent : Util.alpha(root.foreground, 0.35)
                }
                Column {
                  id: serviceText
                  anchors { left: dot.right; leftMargin: Style.spacing.lg; right: fix.visible ? fix.left : parent.right; verticalCenter: parent.verticalCenter }
                  PageText { width: parent.width; text: serviceRow.modelData.title }
                  PageText { width: parent.width; text: serviceRow.mine ? "Starting again..." : serviceRow.modelData.text
                    opacity: 0.7; font.pixelSize: Readable.px(Style.font.caption) }
                }
                SheetAction {
                  id: fix
                  anchors { right: parent.right; verticalCenter: parent.verticalCenter }
                  width: Style.space(130)
                  visible: serviceRow.modelData.action !== ""
                  enabled: root.busy === ""
                  primary: true
                  label: serviceRow.modelData.action === "reboot" ? "Restart phone" : "Restart"
                  onTapped: serviceRow.modelData.action === "reboot" ? Quickshell.execDetached(["omamobile-reboot"])
                    : root.act("repair", serviceRow.modelData.name, serviceRow.modelData.title + " didn't start. Restarting the phone may help.")
                }
              }
            }
          }
        }
      }
    }
  }

  // ---------------------------------------------------------------- pieces (inline components have their own scope)

  component PageText: Text {
    textFormat: Text.PlainText
    color: Commons.Color.popups.text
    font.family: Style.font.family
    font.pixelSize: Style.font.body
    wrapMode: Text.Wrap
  }

  component Choices: Flow {
    id: choices
    property var options: []
    property int current: -1
    property bool waiting: false
    signal picked(int value)
    width: parent ? parent.width : 0
    spacing: Style.spacing.md
    Repeater {
      model: choices.options
      delegate: SheetAction {
        required property var modelData
        width: (choices.width - choices.spacing * 2) / 3
        label: modelData[1]
        primary: modelData[0] === choices.current
        enabled: !choices.waiting
        onTapped: if (!primary) choices.picked(modelData[0])
      }
    }
  }

  component SectionLabel: Text {
    width: parent ? parent.width : 0
    topPadding: Style.spacing.md
    textFormat: Text.PlainText
    color: Commons.Color.popups.text
    opacity: 0.7
    font.family: Style.font.family
    font.pixelSize: Readable.px(Style.font.caption)
    font.bold: true
  }

  component SettingRow: Item {
    id: settingItem
    property string title: ""
    property string note: ""
    property bool checked: false
    signal toggled()
    width: parent ? parent.width : 0
    height: visible ? Math.max(Math.max(44, Style.space(48)), settingText.implicitHeight + Style.spacing.md * 2) : 0
    opacity: enabled ? 1 : 0.55
    Accessible.role: Accessible.CheckBox
    Accessible.name: settingItem.title
    Accessible.checked: settingItem.checked

    Column {
      id: settingText
      anchors.left: parent.left
      anchors.right: settingSwitch.left
      anchors.rightMargin: Style.spacing.lg
      anchors.verticalCenter: parent.verticalCenter
      Text {
        width: parent.width
        textFormat: Text.PlainText
        text: settingItem.title
        color: Commons.Color.popups.text
        font.family: Style.font.family
        font.pixelSize: Style.font.body
        wrapMode: Text.Wrap
      }
      Text {
        width: parent.width
        visible: settingItem.note !== ""
        textFormat: Text.PlainText
        text: settingItem.note
        color: Commons.Color.popups.text
        opacity: 0.7
        font.family: Style.font.family
        font.pixelSize: Readable.px(Style.font.caption)
        wrapMode: Text.Wrap
      }
    }

    // The whole row toggles, as on Android; the switch shows the state.
    MouseArea {
      anchors.fill: parent
      enabled: settingItem.enabled
      onClicked: settingItem.toggled()
    }

    ToggleSwitch {
      id: settingSwitch
      anchors.right: parent.right
      anchors.verticalCenter: parent.verticalCenter
      checked: settingItem.checked
      interactive: false
    }
  }

  component GlyphTap: Item {
    id: glyphItem
    property string glyph: ""
    property color foreground: Commons.Color.popups.text
    readonly property int touchSize: Math.max(44, Style.space(48))
    signal tapped()
    width: glyphItem.touchSize
    height: glyphItem.touchSize

    Rectangle {
      anchors.fill: parent
      radius: Style.cornerRadius
      color: glyphTouch.pressed ? Style.pressedFillFor(glyphItem.foreground, Commons.Color.accent) : "transparent"
    }

    Text {
      anchors.centerIn: parent
      textFormat: Text.PlainText
      text: glyphItem.glyph
      color: glyphItem.foreground
      font.family: Style.font.family
      font.pixelSize: Style.font.iconLarge
    }

    MouseArea {
      id: glyphTouch
      anchors.fill: parent
      onClicked: glyphItem.tapped()
    }
  }

  component SheetAction: BorderSurface {
    id: actionItem
    property string label: ""
    property bool primary: false
    property color foreground: Commons.Color.popups.text
    readonly property int touchSize: Math.max(44, Style.space(48))
    signal tapped()
    height: visible ? actionItem.touchSize : 0
    radius: Style.cornerRadius
    opacity: enabled ? 1 : 0.45
    color: actionTouch.pressed ? Style.pressedFillFor(actionItem.foreground, Commons.Color.accent)
      : actionItem.primary ? Util.alpha(Commons.Color.accent, Style.selectedFillAlpha)
      : Style.normalFillFor(actionItem.foreground, Commons.Color.accent)
    borderSpec: Border.controlSpec(actionItem.primary ? "selected" : "normal", actionItem.foreground, Commons.Color.accent)

    Text {
      anchors.centerIn: parent
      width: parent.width - Style.spacing.lg * 2
      horizontalAlignment: Text.AlignHCenter
      textFormat: Text.PlainText
      text: actionItem.label
      color: actionItem.primary ? Commons.Color.accent : actionItem.foreground
      font.family: Style.font.family
      font.pixelSize: Style.font.subtitle
      font.bold: true
      elide: Text.ElideRight
    }

    MouseArea {
      id: actionTouch
      anchors.fill: parent
      enabled: actionItem.enabled
      onClicked: actionItem.tapped()
    }
  }
}
