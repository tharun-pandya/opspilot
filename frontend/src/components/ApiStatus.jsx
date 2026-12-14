import { useEffect, useState } from "react";
import { getHealth } from "../api/client";

export default function ApiStatus() {
  const [online, setOnline] = useState(false);

  useEffect(() => {
    let active = true;
    const check = () => getHealth().then(
      () => { if (active) setOnline(true); },
      () => { if (active) setOnline(false); },
    );
    check();
    const timer = setInterval(check, 15000);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, []);

  return (
    <span className={`badge ${online ? "text-bg-success" : "text-bg-secondary"}`}>
      {online ? "API online" : "API offline"}
    </span>
  );
}
