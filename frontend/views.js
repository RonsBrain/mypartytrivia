import m from "mithril";
import { Game } from "./models";

export const StartView = {
  newGame: () => {
    let body = {"score_type": "normal"}
    return m.request({
      method: "POST",
      url: "/api/games",
      body: body
    }).then((result) => {
      Game.code = result.code;
      m.route.set("/games/:code", {code: result.code});
    });
  },
  view: () => {
    return [
      m("h1", "My Party Trivia"),
      m("button", {"onclick": StartView.newGame}, "New Game"),
      m("button", "Join Game")
    ];
  }
}

export const SentinalView = {
  oninit: (vnode) => {
    if (Game.eventSource === null) {
      Game.eventSource = new EventSource("/api/games/" + vnode.attrs.code + "/events");
      Game.eventSource.onmessage = SentinalView.onmessage;
    }
  },
  onmessage: (ev) => {
    let data = JSON.parse(ev.data);
    Game.counter = data.counter;
    Game.maxCounter = data.max_counter;
    m.redraw();
  },
  view: (vnode) => {
    return [
      m("h3", vnode.attrs.code),
      m("div.counter-container", m("div.counter", {style: {width: (Game.counter / Game.maxCounter) * 100 + "%"}}))
    ];
  }
}
