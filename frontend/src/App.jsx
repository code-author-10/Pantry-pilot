import React, { useState } from "react";
import {
  Leaf,
  LayoutDashboard,
  Refrigerator,
  ChefHat,
  AlertTriangle,
  Package,
  Plus,
  Trash2,
  Timer,
} from "lucide-react";
import {
  Shell,
  Header,
  Stat,
  Panel,
  Field,
  Select,
  Empty,
  Meter,
  Badge,
  Loading,
  useResource,
  today,
} from "./shared.jsx";
const nav = [
  { label: "Overview", icon: LayoutDashboard },
  { label: "Inventory", icon: Refrigerator },
  { label: "Recipe ideas", icon: ChefHat },
];
const cats = ["Produce", "Protein", "Dairy", "Pantry", "Other"];
const recipeIcons = {
  "Garden grain bowl": "🥗",
  "Chickpea tomato stew": "🍲",
  "Spinach egg skillet": "🍳",
  "Banana oat breakfast": "🥣",
  "Tomato rice scramble": "🍚",
};
const emoji = {
  Produce: "🥬",
  Protein: "🥚",
  Dairy: "🥛",
  Pantry: "🫘",
  Other: "📦",
};
export default function App() {
  const [page, setPage] = useState("Overview"),
    [filter, setFilter] = useState("All"),
    [expanded, setExpanded] = useState(""),
    [form, setForm] = useState({
      name: "",
      quantity: "",
      category: "Produce",
      expires: today(),
    });
  const r = useResource("/pantry"),
    d = r.data;
  const change = (k, v) => setForm((f) => ({ ...f, [k]: v }));
  const add = async (e) => {
    e.preventDefault();
    if (await r.mutate("/items", "POST", form))
      setForm((f) => ({ ...f, name: "", quantity: "" }));
  };
  const recipeList = d && (
    <div className="cards">
      {d.recipes.map((x, i) => (
        <article className="recipe" key={x.name}>
          <div className={"recipe-art recipe-" + i}>
            <span>{recipeIcons[x.name] || "🍽️"}</span>
            <Badge tone={x.score === 100 ? "good" : "accent"}>
              {x.score}% match
            </Badge>
          </div>
          <div className="recipe-body">
            <div className="spread">
              <h3>{x.name}</h3>
              <span className="small muted flex">
                <Timer size={14} />
                {x.minutes}m
              </span>
            </div>
            <Meter value={x.score} />
            <div className="small muted">
              Available: {x.matched.join(", ") || "none"}
            </div>
            {x.rescue.length > 0 && (
              <div className="flex">
                <Badge tone="warn">Use soon: {x.rescue.join(", ")}</Badge>
              </div>
            )}
            <div className="small muted">
              {x.missing.length
                ? "Missing: " + x.missing.join(", ")
                : "All listed ingredients available"}
            </div>
            <button
              className="secondary"
              onClick={() => setExpanded(expanded === x.name ? "" : x.name)}
            >
              {expanded === x.name ? "Hide steps" : "View recipe"}
            </button>
            {expanded === x.name && (
              <ol className="detail">
                {x.steps.map((s) => (
                  <li key={s}>{s}</li>
                ))}
              </ol>
            )}
          </div>
        </article>
      ))}
    </div>
  );
  const inventory = d && (
    <Panel title="Inventory" detail="Sorted by use-by date">
      <div className="flex" style={{ marginBottom: 16 }}>
        {["All", "Use soon", "Past date"].map((x) => (
          <button
            key={x}
            className={"chip " + (filter === x ? "selected" : "")}
            onClick={() => setFilter(x)}
          >
            {x}
          </button>
        ))}
      </div>
      {d.items
        .filter(
          (i) =>
            filter === "All" ||
            (filter === "Use soon" && i.days_left >= 0 && i.days_left <= 3) ||
            (filter === "Past date" && i.days_left < 0),
        )
        .map((i) => (
          <div className="listrow" key={i.id}>
            <div className="flex">
              <span className="foodicon">{emoji[i.category]}</span>
              <div>
                <strong style={{ textTransform: "capitalize" }}>
                  {i.name}
                </strong>
                <div className="sub">
                  {i.quantity} · {i.category}
                </div>
              </div>
            </div>
            <div className="flex">
              <Badge
                tone={
                  i.days_left < 0 ? "bad" : i.days_left <= 3 ? "warn" : "good"
                }
              >
                {i.days_left < 0
                  ? "Past date"
                  : i.days_left === 0
                    ? "Today"
                    : i.days_left + " days"}
              </Badge>
              <button
                className="iconbutton"
                title="Remove item"
                aria-label={"Remove " + i.name}
                onClick={() => r.mutate("/items/" + i.id, "DELETE")}
              >
                <Trash2 size={15} />
              </button>
            </div>
          </div>
        ))}
      {!d.items.filter(
        (i) =>
          filter === "All" ||
          (filter === "Use soon" && i.days_left >= 0 && i.days_left <= 3) ||
          (filter === "Past date" && i.days_left < 0),
      ).length && <Empty text="No items in this view." />}
    </Panel>
  );
  return (
    <Shell
      brand="Pantry Pilot"
      tagline="Kitchen inventory"
      Icon={Leaf}
      nav={nav}
      active={page}
      onNavigate={setPage}
      {...r}
      onReload={r.load}
    >
      {!d ? (
        r.loading ? (
          <Loading />
        ) : (
          <Empty text="Unable to load the workspace. Check the API and use the reload button." />
        )
      ) : (
        <>
          <Header
            title={page === "Overview" ? "Pantry overview" : page}
            description="Check use-by dates and available ingredients."
          />
          {page === "Overview" && (
            <div className="stats">
              <Stat
                label="Ingredients stocked"
                value={d.items.length}
                icon={Package}
                note="Active inventory records"
              />
              <Stat
                label="Use in 3 days"
                value={d.expiring}
                icon={AlertTriangle}
                note="Check use-by dates"
              />
              <Stat
                label="Recipes ready"
                value={d.recipes.filter((x) => x.score === 100).length}
                icon={ChefHat}
                note="Exact ingredient match"
              />
            </div>
          )}
          {(page === "Overview" || page === "Inventory") && (
            <div className="columns">
              {inventory}
              <Panel
                title="Add an ingredient"
                detail="Enter the date on the package."
              >
                <form className="form" onSubmit={add}>
                  <Field
                    label="Ingredient"
                    placeholder="e.g. tomato"
                    required
                    value={form.name}
                    onChange={(e) => change("name", e.target.value)}
                  />
                  <Field
                    label="Quantity"
                    placeholder="e.g. 2 pcs"
                    required
                    value={form.quantity}
                    onChange={(e) => change("quantity", e.target.value)}
                  />
                  <Select
                    label="Category"
                    value={form.category}
                    onChange={(e) => change("category", e.target.value)}
                  >
                    {cats.map((v) => (
                      <option key={v}>{v}</option>
                    ))}
                  </Select>
                  <Field
                    label="Use-by date"
                    type="date"
                    value={form.expires}
                    required
                    onChange={(e) => change("expires", e.target.value)}
                  />
                  <button className="primary">
                    <Plus size={16} /> Add to pantry
                  </button>
                </form>
                <div className="callout section-gap">
                  <strong className="small">Storage and use-by dates</strong>
                  <p>
                    Check packaging and storage instructions. A matching
                    ingredient is not necessarily safe to eat.
                  </p>
                </div>
              </Panel>
            </div>
          )}
          {(page === "Overview" || page === "Recipe ideas") && (
            <div className="section-gap">
              <Panel
                title="Recipe matches"
                detail="Ranked by ingredient match, then soon-to-expire ingredients. Quantities are not evaluated."
              >
                {recipeList}
              </Panel>
            </div>
          )}
        </>
      )}
    </Shell>
  );
}
