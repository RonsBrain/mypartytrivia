import m from "mithril";

StartView = {
  view: () => {
    return m("div", "Hello");
  }
}

m.mount(document.body, StartView);
