import m from "mithril";
import { Game, JoinInfo } from "./models";

export const Start = {
  oninit: () => {
    if (Game.eventSource !== null) {
      Game.eventSource.close();
      Game.eventSource = null;
    }
  },
  newGame: () => {
    let body = {"score_type": "normal"}
    return m.request({
      method: "POST",
      url: "/api/games",
      body: body
    }).then((result) => {
      Game.gameInfo = result;
      m.route.set("/games/:code", {code: result.code});
    });
  },
  joinGame: () => {
    m.route.set("/join");
  },
  view: () => {
    return [
      m("h1", "My Party Trivia"),
      m("button", {"onclick": Start.newGame}, "New Game"),
      m("button", {"onclick": Start.joinGame}, "Join Game")
    ];
  }
}

export const Sentinal = {
  oninit: (vnode) => {
    if (Game.eventSource === null) {
      Game.eventSource = new EventSource("/api/games/" + vnode.attrs.code + "/events");
      Game.eventSource.addEventListener("counter", Sentinal.updateCounter);
    }
    return m.request(
      {
        method: "GET",
        url: "/api/games/" + vnode.attrs.code
      }
    ).then((result) => {
      Game.gameInfo = result;
    });
  },
  updateCounter: (ev) => {
    let data = JSON.parse(ev.data);
    Game.gameInfo.counter = data.counter;
    Game.gameInfo.max_counter = data.max_counter;
    m.redraw();
  },
  view: (vnode) => {
    if (Game.gameInfo === null) {
      return [];
    }

    let answers = Game.gameInfo.current_question.answers.map((answer) => {
      return m("div.answer_text", answer.text);
    });

    return [
      m("div.question", [
        m("div", Game.gameInfo.current_question.text),
        ...answers
      ]),
      m(
        "div.counter-container",
        m(
          "div.counter",
          {
            style: {
              width: (Game.gameInfo.counter / Game.gameInfo.max_counter) * 100 + "%"
            }
          }
        )
      )
    ];
  }
}

export const Join = {
  onsubmit: (ev) => {
    ev.preventDefault();
    let code = ev.target.querySelector("input").value.toUpperCase();
    return m.request({
      method: "HEAD",
      url: "/api/games/" + code
    }).then((result) => {
      Game.errorMessage = null;
      m.route.set("/join/" + code);
    }).catch((err) => {
      Game.errorMessage = "Could not find game " + code;
    });
  },
  view: () => {
    let errorMessage = null;
    if (Game.errorMessage !== null) {
      errorMessage = m("div", Game.errorMessage);
    }
    return [
      m("h3", "Join a game"),
      errorMessage,
      m("form",
        {onsubmit: Join.onsubmit},
        [
          m("label", "Game code: "),
          m("input[type=text]"),
          m("button[type=submit]", "Join")
        ]
      )
    ];
  }
}

export const JoinGame = {
  oninit: (vnode) => {
    JoinInfo.code = vnode.attrs.code;
  },
  radioChange: (ev) => {
    JoinInfo.observer = ev.target.value === "true";
  },
  onsubmit: (ev) => {
    ev.preventDefault();
    if (JoinInfo.observer) {
      m.route.set("/games/:code", {code: JoinInfo.code});
    } else {
      let body = {name: ev.target.querySelector("input[type=text]").value};
      return m.request({
        method: "POST",
        url: "/api/games/" + JoinInfo.code,
        body: body
      }).then((result) => {
        m.route.set("/games/:code", {code: JoinInfo.code});
      });
    }
  },
  view: (vnode) => {
    let nameField = null;
    if (!JoinInfo.observer) {
      nameField = m("div",
        [
          m("label", "Name:"),
          m("input[type=text]", {name: "name"}),
        ]
      );
    }

    return [
      m("h3", vnode.attrs.code),
      m("form",
        { onsubmit: JoinGame.onsubmit },
        [
          m("div",
            [
              m("fieldset", "Are you playing?"),
              m("label", "Yes"),
              m(
                "input[type=radio]",
                {
                  name: "observer",
                  value: false,
                  checked: !JoinInfo.observer,
                  onchange: JoinGame.radioChange
                }
              ),
              m("label", "No"),
              m(
                "input[type=radio]",
                {
                  name: "observer",
                  value: true,
                  checked: JoinInfo.observer,
                  onchange: JoinGame.radioChange
                }
              )
            ]
          ),
          nameField,
          m("button[type=submit]", "Join")
        ]
      )
    ];
  }
}
