from trader.live.push import channel_for, expo_message


def test_channel_and_sound_per_signal_type():
    assert channel_for("ORDER") == channel_for("FILLED") == channel_for("TEST") == "orders"
    assert channel_for("STOP_MOVE") == channel_for("CLOSED") == "updates"
    e = expo_message("ExponentPushToken[x]", {"type": "STOP_MOVE", "title": "t", "body": "b"})
    assert e["channelId"] == "updates" and e["sound"] == "koroux_update.wav"
    o = expo_message("ExponentPushToken[x]", {"type": "ORDER", "title": "t", "body": "b"}, "size 1")
    assert o["channelId"] == "orders" and o["sound"] == "koroux_order.wav" and o["body"] == "b · size 1"
