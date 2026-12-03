const $ = id => document.getElementById(id);

const CRIT = [
    ["Au moins 12 caractères", p => p.length >= 12],
    ["Au moins une lettre majuscule", p => /[A-Z]/.test(p)],
    ["Au moins une lettre minuscule", p => /[a-z]/.test(p)],
    ["Au moins un chiffre", p => /[0-9]/.test(p)],
    ["Au moins un caractère spécial parmi ! @ # $ % ^ & *", p => /[!@#$%^&*]/.test(p)]
];

async function api(url, body) {
    const response = await fetch(url, body ? {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body)
    } : {});
    return response.json();
}

let crit = function () {
    const password = $("mdp").value;
    $("crit").innerHTML = CRIT.map(([text, test]) =>
        `<li class="${test(password) ? "ok" : "ko"}">${test(password) ? "✓" : "✗"} ${text}</li>`
    ).join("");
};

let liste = async function () {
    const data = await api("/api/comptes");
    const list = $("list");
    list.replaceChildren();

    if (!data.comptes.length) {
        list.innerHTML = '<li class="mut">Aucun compte.</li>';
        return;
    }

    data.comptes.forEach(account => {
        const name = typeof account === "string" ? account : account.compte;
        const password = typeof account === "string" ? null : account.mot_de_passe;
        const item = document.createElement("li");
        const nameElement = document.createElement("span");
        const secret = document.createElement("span");
        const value = document.createElement("span");

        nameElement.textContent = name || "Compte sans nom";
        secret.className = "secret";
        value.className = "secret-value";
        value.textContent = "••••••••";

        if (password) {
            const eye = document.createElement("button");
            eye.className = "eye";
            eye.type = "button";
            eye.setAttribute("aria-label", "Afficher le mot de passe");
            eye.setAttribute("aria-pressed", "false");
            eye.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/></svg>';
            eye.addEventListener("click", () => {
                const visible = eye.getAttribute("aria-pressed") === "true";
                value.textContent = visible ? "••••••••" : password;
                eye.setAttribute("aria-pressed", String(!visible));
                eye.setAttribute("aria-label", visible ? "Afficher le mot de passe" : "Masquer le mot de passe");
            });
            secret.append(value, eye);
        } else {
            secret.append(value);
        }

        item.append(nameElement, secret);
        list.append(item);
    });
};

$("mdp").oninput = crit;
$("voir").onchange = event => {
    $("mdp").type = event.target.checked ? "text" : "password";
};
$("len").oninput = event => {
    $("lenv").textContent = event.target.value;
};

$("save").onclick = async () => {
    const data = await api("/api/enregistrer", {
        compte: $("compte").value,
        mot_de_passe: $("mdp").value
    });
    $("smsg").className = "msg " + (data.ok ? "ok" : "ko");
    $("smsg").innerHTML = data.ok
        ? "Enregistré dans le fichier JSON."
        : data.erreurs.map(error => "✗ " + error).join("<br>");
    if (data.ok) {
        $("mdp").value = "";
        $("compte").value = "";
        crit();
        liste();
    }
};

$("genb").onclick = async () => {
    const data = await api("/api/generer", {
        longueur: +$("len").value,
        majuscules: $("maj").checked,
        minuscules: $("min").checked,
        chiffres: $("chi").checked,
        speciaux: $("spe").checked
    });
    $("gmsg").textContent = data.erreurs ? data.erreurs[0] : "";
    $("gmsg").className = "msg ko";
    $("gen").textContent = data.mot_de_passe || "";
};

$("copy").onclick = async () => {
    const text = $("gen").textContent;
    if (!text) return;
    await navigator.clipboard.writeText(text);
    $("gmsg").className = "msg ok";
    $("gmsg").textContent = "Copié !";
};

$("use").onclick = () => {
    $("mdp").value = $("gen").textContent;
    crit();
};

crit();
liste();

const originalCrit = crit;
crit = function () {
    originalCrit();
    const password = $("mdp").value;
    const count = CRIT.filter(([, test]) => test(password)).length;
    const bar = $("bar");
    bar.style.width = (password ? count * 20 : 0) + "%";
    bar.style.background = ["#d92d20", "#d92d20", "#f79009", "#eab308", "#66c61c", "#2fbf8a"][count];
};
$("mdp").oninput = crit;
crit();

const originalList = liste;
liste = async function () {
    await originalList();
    $("nb").textContent = $("list").querySelectorAll("li:not(.mut)").length;
};
liste();

new MutationObserver(() => {
    const generated = $("gen");
    generated.classList.remove("pop");
    void generated.offsetWidth;
    generated.classList.add("pop");
}).observe($("gen"), { childList: true, characterData: true, subtree: true });

document.querySelectorAll("button").forEach(button => button.addEventListener("click", event => {
    const rect = button.getBoundingClientRect();
    const ripple = document.createElement("span");
    const diameter = Math.max(rect.width, rect.height);
    ripple.className = "rip";
    ripple.style.cssText = `width:${diameter}px;height:${diameter}px;left:${event.clientX - rect.left - diameter / 2}px;top:${event.clientY - rect.top - diameter / 2}px`;
    button.appendChild(ripple);
    setTimeout(() => ripple.remove(), 600);
}));

const calm = matchMedia("(prefers-reduced-motion:reduce)").matches;
document.querySelectorAll(".card").forEach(card => {
    card.addEventListener("mousemove", event => {
        const rect = card.getBoundingClientRect();
        const x = (event.clientX - rect.left) / rect.width;
        const y = (event.clientY - rect.top) / rect.height;
        card.style.setProperty("--mx", x * 100 + "%");
        card.style.setProperty("--my", y * 100 + "%");
        if (!calm && card.classList.contains("tilt") && innerWidth > 820) {
            card.style.transform = `rotateY(${(x - .5) * 8}deg) rotateX(${(.5 - y) * 8}deg)`;
        }
    });
    card.addEventListener("mouseleave", () => card.style.transform = "");
});
