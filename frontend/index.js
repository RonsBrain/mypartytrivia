import m from "mithril";
import * as Views from "./views";

m.route(document.body, "/",
  {
    "/": Views.StartView,
    "/games/:code": Views.SentinalView,
  }
);
