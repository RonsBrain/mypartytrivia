import m from "mithril";
import { GameInfo, JoinInfo } from "./models";

export const Start = {
  oninit: () => {
    if (GameInfo.eventSource !== null) {
      GameInfo.eventSource.close();
      GameInfo.eventSource = null;
    }
  },
  newGame: () => {
    let body = {"score_type": "normal"}
    return m.request({
      method: "POST",
      url: "/api/games",
      body: body
    }).then((result) => {
      GameInfo.gameInfo = result;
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

export const Game = {
  oninit: (vnode) => {
    if (GameInfo.eventSource === null) {
      GameInfo.eventSource = new EventSource("/api/games/" + vnode.attrs.code + "/events");
      GameInfo.eventSource.addEventListener("counter", Game.updateCounter);
      GameInfo.eventSource.addEventListener("questionUpdate", Game.updateQuestion);
      GameInfo.eventSource.addEventListener("answerInfo", Game.showAnswer);
      GameInfo.eventSource.addEventListener("playersUpdate", Game.updatePlayers);
    }
    let gameRequest = m.request(
      {
        method: "GET",
        url: "/api/games/" + vnode.attrs.code
      }
    ).then((result) => {
      GameInfo.gameInfo = result;
    });

    let playerRequest = m.request(
      {
        method: "GET",
        url: "/api/games/" + vnode.attrs.code + "/players/self"
      }
    ).then((result) => {
      GameInfo.playerInfo = result;
    }).catch(() => {
      GameInfo.playerInfo = null;
    });

    return Promise.all([gameRequest, playerRequest]).then(() => {});
  },
  updateCounter: (ev) => {
    let data = JSON.parse(ev.data);
    GameInfo.gameInfo.counter = data.counter;
    GameInfo.gameInfo.max_counter = data.max_counter;
    m.redraw();
  },
  updateQuestion: (ev) => {
    let data = JSON.parse(ev.data);
    GameInfo.gameInfo.current_question = data.question;
    m.redraw();
  },
  showAnswer: (ev) => {
    let data = JSON.parse(ev.data);
    GameInfo.gameInfo.current_question.correct_id = data.correct_id;
    m.redraw();
  },
  updatePlayers: (ev) => {
    GameInfo.allPlayers = JSON.parse(ev.data)["players"];
    if (GameInfo.playerInfo !== null) {
      GameInfo.allPlayers.forEach((player) => {
        if (player.id === GameInfo.playerInfo.id) {
          GameInfo.playerInfo.score = player.score;
        }
      });
    }
    m.redraw();
  },
  postAnswer: (ev) => {
    let body = { "answer_id": ev.target.dataset.answerid };
    return m.request(
      {
        method: "POST",
        url: "/api/games/" + GameInfo.gameInfo.code + "/players/" + GameInfo.playerInfo.id + "/answer",
        body: body
      }
    ).then((result) => {
      GameInfo.playerInfo = result;
    });
  },
  view: (vnode) => {
    if (GameInfo.gameInfo === null) {
      return [];
    }

    let answers = GameInfo.gameInfo.current_question.answers.map((answer) => {
      let tag = "div.answer_text";
      let attrs = {"data-answerid": answer.id};

      if (GameInfo.gameInfo.current_question.correct_id !== null) {
        if (answer.id == GameInfo.gameInfo.current_question.correct_id) {
          tag = tag + ".correct";
        } else {
          tag = tag + ".incorrect";
        }
      } else {
        attrs.onclick = Game.postAnswer;
      }
      
      if (GameInfo.playerInfo && GameInfo.playerInfo.current_answer === answer.id) {
        tag = tag + ".selected";
      }

      return m(tag, attrs, answer.text);
    });

    let playerInfo = [];

    if (GameInfo.playerInfo !== null) {

      playerInfo = m("div.player", [
        m("span", GameInfo.playerInfo.name),
        m("span", " - " + GameInfo.playerInfo.score)
      ]);
    }

    return [
      nav(vnode),
      playerInfo,
      m("div.question", [
        m("div", GameInfo.gameInfo.current_question.text),
        ...answers
      ]),
      m(
        "div.counter-container",
        m(
          "div.counter",
          {
            style: {
              width: (GameInfo.gameInfo.counter / GameInfo.gameInfo.max_counter) * 100 + "%"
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
      GameInfo.errorMessage = null;
      m.route.set("/join/" + code);
    }).catch(() => {
      GameInfo.errorMessage = "Could not find game " + code;
    });
  },
  view: () => {
    let errorMessage = null;
    if (GameInfo.errorMessage !== null) {
      errorMessage = m("div", GameInfo.errorMessage);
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
        GameInfo.playerInfo = result;
        m.route.set("/games/:code", {code: JoinInfo.code});
      }).catch(() => {
        GameInfo.playerInfo = null;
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

const nav = (vnode) => {
  if (GameInfo.playerInfo !== null) {
    return m("div.nav", [
      m(
        "button",
        {
          "onclick": () => {
            m.route.set("/games/:code", {"code": vnode.attrs.code});
          }
        },
        "Question"
      ),
      m(
        "button", {
          "onclick": () => {
            m.route.set("/games/:code/scores", {"code": vnode.attrs.code});
          },
        },
        "Scores"
      )
    ]);
  } else {
    return [];
  }
}

export const Scores = {
  oninit:(vnode) => {
    let allPlayers = m.request({
      method: "GET",
      url: "/api/games/" + vnode.attrs.code + "/players"
    }).then((result) => {
      GameInfo.allPlayers = result;
    });

    return Promise.all([Game.oninit(vnode), allPlayers]);
  },
  view: (vnode) => {
    return m("div", [
      nav(vnode),
      m("table", [
        m("thead", [
          m("tr", [
            m("th", "Name"),
            m("th", "Score"),
          ]),
        ]),
        m("tbody",
          GameInfo.allPlayers.map((player) => {
            return m("tr", [
              m("td", player.name),
              m("td", player.score),
            ])
          })
        )
      ])
    ]);
  }
}
