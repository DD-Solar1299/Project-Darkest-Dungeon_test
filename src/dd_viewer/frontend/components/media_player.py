"""Plays one sound or video from bytes that were already read; no file path reaches the player.

Qt's own multimedia part does the decoding. It is loaded on first use, so a computer where it cannot
start loses only this widget.
"""
from PySide6.QtCore import QBuffer,QByteArray,QIODevice,QObject,Qt,QUrl,Signal
from PySide6.QtWidgets import QHBoxLayout,QSlider,QVBoxLayout,QWidget
from shiboken6 import delete
from dd_viewer.frontend.components.primitives import ActionButton,label as plain_label


def clock(ms):
    seconds=max(0,ms)//1000
    return f"{seconds//60}:{seconds%60:02d}"


def settle_notifications(sender,signal):
    """Make ``sender`` look up its Python overrides of (dis)connectNotify now, on this thread.

    Qt's audio thread disconnects from the audio output while it holds a Qt lock. The first such call
    on an object made in Python waits for the interpreter lock, and the main thread may hold that one
    while it waits for the Qt lock: the program then stops for good. The answer is kept per object, so
    asking once here means the audio thread never has to.
    """
    probe=QObject()
    signal.connect(probe.deleteLater)
    delete(probe)      # ends the connection the way the audio thread does


class MediaPlayer(QWidget):
    """Play/pause, position and volume. ``failed`` fires once when the content cannot be decoded."""
    failed=Signal()

    def __init__(self,name,data,video,texts,parent=None):
        super().__init__(parent)
        from PySide6.QtMultimedia import QAudioOutput,QMediaPlayer
        self.setObjectName("mediaPlayer")
        self.texts=texts
        self._playing=QMediaPlayer.PlaybackState.PlayingState
        column=QVBoxLayout(self)
        column.setContentsMargins(0,0,0,0)
        self.player=QMediaPlayer(self)
        self.audio=QAudioOutput(self)
        settle_notifications(self.audio,self.audio.volumeChanged)
        self.player.setAudioOutput(self.audio)
        self.screen=None
        if video:
            from PySide6.QtMultimediaWidgets import QVideoWidget
            self.screen=QVideoWidget(self)
            self.screen.setObjectName("mediaScreen")
            self.screen.setMinimumSize(240,200)
            self.player.setVideoOutput(self.screen)
            column.addWidget(self.screen)
        row=QHBoxLayout()
        self.toggle=ActionButton(role="primary")
        self.toggle.setObjectName("mediaToggle")
        self.toggle.clicked.connect(self.play_pause)
        row.addWidget(self.toggle)
        self.position=self._slider("mediaPosition",texts["position"])
        self.position.setRange(0,0)
        self.position.sliderMoved.connect(self.player.setPosition)
        row.addWidget(self.position,1)
        self.time=plain_label("0:00 / 0:00",wrap=False)
        self.time.setObjectName("mediaTime")
        row.addWidget(self.time)
        column.addLayout(row)
        row=QHBoxLayout()
        row.addWidget(plain_label(texts["volume"],wrap=False))
        self.volume=self._slider("mediaVolume",texts["volume"])
        self.volume.setRange(0,100)
        self.volume.valueChanged.connect(lambda v:self.audio.setVolume(v/100))
        self.volume.setValue(60)
        row.addWidget(self.volume,1)
        column.addLayout(row)
        self.player.positionChanged.connect(self._moved)
        self.player.durationChanged.connect(self._length)
        self.player.playbackStateChanged.connect(lambda *_:self._state())
        self.player.errorOccurred.connect(self._error)
        self._bytes=QByteArray(data)
        self._buffer=QBuffer(self._bytes,self)
        self._buffer.open(QIODevice.OpenModeFlag.ReadOnly)
        self.player.setSourceDevice(self._buffer,QUrl(name))
        self._state()

    def _slider(self,name,text):
        slider=QSlider(Qt.Orientation.Horizontal)
        slider.setObjectName(name)
        slider.setAccessibleName(text)
        slider.setToolTip(text)
        return slider

    def play_pause(self):
        if self.player.playbackState()==self._playing:
            self.player.pause()
        else:
            self.player.play()

    def stop(self):
        """Called before the widget goes away or its screen is left."""
        self.player.stop()

    def _state(self):
        text=self.texts["pause" if self.player.playbackState()==self._playing else "play"]
        self.toggle.setText(text)
        self.toggle.setAccessibleName(text)

    def _length(self,ms):
        self.position.setRange(0,ms)
        self._moved(self.player.position())

    def _moved(self,ms):
        if not self.position.isSliderDown():
            self.position.setValue(ms)
        self.time.setText(f"{clock(ms)} / {clock(self.player.duration())}")

    def _error(self,*_):
        self.toggle.setEnabled(False)
        self.failed.emit()
