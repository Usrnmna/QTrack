// Online acceptance only. Pin the public three-part design before opening a browser.
const assert = require("node:assert/strict");
const {createHash} = require("node:crypto");
const fs = require("node:fs/promises");
const path = require("node:path");
const {chromium} = require("playwright");

const digest = "da361396ac3203c5ea3d8ff8d9ee960e42b2b7acb4d8dcb7e7e31eb40e392477";
const origin = "https://trackplanner.app";
const hash = bytes => createHash("sha256").update(bytes).digest("hex");

function compare(input, output) {
    // The hosted writer may reverse an undirected joint or wrap an angle.
    assert.equal(output.version, 3);
    assert.deepEqual(output.libraries, input.libraries);
    assert.deepEqual(output.boundary, input.boundary);
    assert.equal(output.parts.length, input.parts.length);
    for (const [id, definition, x, y, angle] of input.parts) {
        const part = output.parts.find(p => p[0] === id);
        assert.equal(part[1], definition);
        assert.ok(Math.hypot(part[2] - x, part[3] - y) < 1e-12);
        const delta = (part[4] - angle) * Math.PI / 180;
        assert.ok(Math.abs(Math.atan2(Math.sin(delta), Math.cos(delta))) < 1e-10 * Math.PI / 180);
    }
    const joints = plan => plan.connections.map(([a,i,b,j]) =>
        [a + "/" + i, b + "/" + j].sort().join(" ")).sort();
    assert.deepEqual(joints(output), joints(input));
}

async function main() {
    const [source, report] = process.argv.slice(2);
    const raw = await fs.readFile(source);
    assert.equal(hash(raw), digest, "Expected the disposable Phase 3 GNOME export");
    const design = JSON.parse(raw);
    const browser = await chromium.launch({executablePath: process.env.CHROMIUM_PATH});
    try {
        const page = await browser.newPage({acceptDownloads:true});
        await page.route("**/*", route => new URL(route.request().url()).origin === origin
            ? route.continue() : route.abort());
        await page.goto(origin + "/app/");
        const button = name => page.getByRole("button", {name, exact:true});
        const menu = async id => {
            await button("Menu").click();
            await page.locator("wam-popup wam-item#" + id + " button").first().click();
        };
        const chooser = page.waitForEvent("filechooser");
        await button("Import from File").click();
        await (await chooser).setFiles({name:"crossing-exchange.trackapp", mimeType:"application/json", buffer:raw});
        await button("Open Part List").waitFor();
        const scene = await page.locator("track-view").evaluate(view =>
            view.scene.map(p => ({id:p.id, endpoints:p.endpoints.map(pt => [pt.x,pt.y])})));
        assert.equal(scene.length, 3);
        const endpoint = (id, i) => scene.find(p => p.id === id).endpoints[i];
        const joint = design.connections[0];
        for (const pt of [endpoint(...joint.slice(0,2)), endpoint(...joint.slice(2))])
            assert.ok(Math.hypot(pt[0]-.0414345406299213, pt[1]-.07633454062992129) < 1e-12);
        const download = page.waitForEvent("download");
        await menu("save-to-file");
        const returned = await fs.readFile(await (await download).path());
        const hosted = JSON.parse(returned);
        compare(design, hosted);
        await menu("shopping-list");
        await page.getByRole("heading",{name:"Shopping List",exact:true}).waitFor();
        await page.getByRole("cell",{name:/2569/}).first().waitFor();
        const cells = await page.getByRole("row").evaluateAll(els => els.map(el =>
            Array.from(el.querySelectorAll("td, th"), c => c.innerText.trim())));
        assert.equal(cells.length, 3, JSON.stringify(cells));
        for (const [number,count] of [["2569","1"],["20-040","2"]])
            assert.ok(cells.some(row => row.some(v => v.includes(number)) && row.includes(count)),
                      JSON.stringify(cells));
        await fs.writeFile(path.join(path.dirname(report), "hosted-return.trackapp"), returned);
        await fs.writeFile(report, JSON.stringify({origin, chromium:browser.version(), input_sha256:digest,
            returned_sha256:hash(returned), hosted, scene, shopping_rows:cells}, null, 2)+"\n");
    } finally {
        await browser.close();
    }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
