import types

import main
from data import default_prefs


def _call(data, chat_id=123, message_id=5):
    msg = types.SimpleNamespace(
        chat=types.SimpleNamespace(id=chat_id),
        message_id=message_id,
        from_user=types.SimpleNamespace(first_name="BATYR_A"),
    )
    return types.SimpleNamespace(id=99, data=data, message=msg), msg


def test_start_and_settings(fake_bot, monkeypatch, store):
    monkeypatch.setattr(main, "bot", fake_bot)
    monkeypatch.setattr(main, "store", store)
    monkeypatch.setattr(main.monitor, "bot", fake_bot)
    monkeypatch.setattr(main.monitor, "store", store)
    monkeypatch.setattr(main.news_monitor, "bot", fake_bot)
    monkeypatch.setattr(main.news_monitor, "store", store)

    call, msg = _call("start")
    main.start(msg)
    assert store.get(123) == default_prefs()
    assert r"BATYR\_A" in fake_bot.messages[-1][1]

    main.menu_settings(call)
    callbacks = [b.callback_data for row in fake_bot.edits[-1][2]["reply_markup"].keyboard for b in row]
    assert "cycle_commodities_ex" in callbacks

    main.toggle_setting(call)
    call_crypto, _ = _call("toggle_crypto")
    main.toggle_setting(call_crypto)
    assert store.get(123)["crypto"] is True

    call_ex, _ = _call("cycle_commodities_ex")
    main.cycle_exchange_per_category(call_ex)
    assert store.get(123)["commodities_ex"] == "investing"


def test_rates_menu_and_news(fake_bot, monkeypatch, store):
    monkeypatch.setattr(main, "bot", fake_bot)
    monkeypatch.setattr(main, "store", store)
    monkeypatch.setattr(main.monitor, "bot", fake_bot)
    monkeypatch.setattr(main.monitor, "store", store)
    monkeypatch.setattr(main.news_monitor, "bot", fake_bot)
    monkeypatch.setattr(main.news_monitor, "store", store)

    call, _ = _call("menu_rates")
    main.menu_rates(call)
    assert fake_bot.answers[-1][2] is True  # данные ещё не собраны

    monkeypatch.setattr(
        main.monitor,
        "rates_snapshot",
        lambda: {"BTC/USDT": 1.23, "GC=F": 2000.5, "^GSPC": 5000.1, "EURUSD=X": 1.08},
    )
    store.ensure(123)
    store.toggle(123, "crypto")
    store.toggle(123, "commodities")
    main.menu_rates(call)
    text = fake_bot.edits[-1][1]
    assert "BTC/USDT" in text and "Золото (Gold)" in text and "S&P 500" in text
    assert "PAXG" not in text

    call_news, _ = _call("toggle_news")
    main.toggle_news_sub(call_news)
    assert store.get(123)["news"] is True
    main.menu_news(call_news)
    assert fake_bot.edits[-1][1]

    main.back_to_main(call)
    assert "Главное меню" in fake_bot.edits[-1][1]
