import QtQuick
import Quickshell
import qs.Commons
import qs.Commons as Commons

Item {
  id: widget

  property var host: null
  property var settings: ({})
  property bool editing: false
  property int cellsWide: 1
  property int cellsHigh: 1
  property bool shown: true
  property var v: host && host.cached ? host.cached : null

  function refresh() {
    if (!host || host.busy) return
    host.run(["/usr/local/bin/phone-glance"], function(result) {
      var c = result.stdout.trim().split(/\s+/)
      if (result.code !== 0 || c.length < 7) return
      widget.v = { pct: +c[0], plugged: c[1] === "1", ma: Math.abs(+c[2]), batt: c[3], cpu: c[4], used: +c[5], total: +c[6] }
      widget.host.setCached(widget.v)
    }, { timeout: 5 })
  }

  Component.onCompleted: refresh()
  onShownChanged: if (shown) refresh()
  Timer { interval: 60000; repeat: true; running: widget.shown; onTriggered: widget.refresh() }

  Row {
    anchors.fill: parent
    anchors.margins: Style.spacing.xl
    Repeater {
      model: [
        { big: widget.v ? widget.v.pct + "%" : "…", small: widget.v ? (widget.v.plugged ? "plugged in" : widget.v.ma + " mA") : "battery" },
        { big: widget.v ? widget.v.cpu + "°" : "…", small: widget.v ? "battery " + widget.v.batt + "°" : "heat" },
        { big: widget.v ? widget.v.used.toFixed(1) : "…", small: widget.v ? "of " + widget.v.total.toFixed(1) + " GB" : "memory" }
      ]
      Column {
        required property var modelData
        width: parent.width / 3
        anchors.verticalCenter: parent.verticalCenter
        spacing: Style.spacing.xs
        Text {
          width: parent.width
          textFormat: Text.PlainText
          text: parent.modelData.big
          color: Commons.Color.accent
          font.family: Style.font.family
          font.pixelSize: Style.font.heading
          horizontalAlignment: Text.AlignHCenter
          fontSizeMode: Text.Fit
        }
        Text {
          width: parent.width
          textFormat: Text.PlainText
          text: parent.modelData.small
          color: widget.host ? widget.host.dimForeground : Commons.Color.menu.text
          font.family: Style.font.family
          font.pixelSize: Style.font.caption
          horizontalAlignment: Text.AlignHCenter
          elide: Text.ElideRight
        }
      }
    }
  }

  MouseArea {
    anchors.fill: parent
    enabled: !widget.editing
    onClicked: if (widget.host) widget.host.launch(["/usr/local/bin/phone-dashboard"])
  }
}
