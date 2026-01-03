import m from "mithril";
import * as Views from "./views";

m.route(document.body, "/",
  {
    "/": Views.Start,
    "/games/:code": Views.Sentinal,
    "/join": Views.Join,
    "/join/:code": Views.JoinGame
  }
);
