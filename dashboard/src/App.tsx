import { useEffect, useState } from "react";
import { ClaimPage } from "./ClaimPage";
import { Instructions } from "./Instructions";
import { Queue } from "./Queue";

function page(route: string) {
  if (route === "#/instructions") return <Instructions />;
  const id = /^#\/claims\/([\w-]+)$/.exec(route)?.[1];
  return id ? <ClaimPage key={id} id={id} /> : <Queue />;
}

export function App() {
  const [route, setRoute] = useState(window.location.hash);

  useEffect(() => {
    const change = () => {
      setRoute(window.location.hash);
    };
    window.addEventListener("hashchange", change);
    return () => {
      window.removeEventListener("hashchange", change);
    };
  }, []);

  return (
    <>
      <header>
        <a className="brand" href="#/">
          UnderCover
        </a>
        <nav>
          <a href="#/">Queue</a>
          <a href="#/instructions">Instructions</a>
        </nav>
      </header>
      <main>{page(route)}</main>
    </>
  );
}
