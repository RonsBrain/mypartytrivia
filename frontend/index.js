import m from "mithril";
import * as Views from "./views";

m.route(document.body, "/",
  {
    "/": Views.Start,
    "/games/:code": Views.Game,
    "/games/:code/scores": Views.Scores,
    "/join": Views.Join,
    "/join/:code": Views.JoinGame
  }
);
