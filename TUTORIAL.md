# Build an album editor with Plasma

Start with [a running copy of Sleeve](README.md#run-it). Use a fresh database for this walkthrough. With the CLI installed, you can run `SLEEVE_DB=lesson.sqlite plasma dev` from the project root. The first eight records are fictional. Feel free to ruin their careers.

## 1. Follow an album URL

Open [Afterglow](http://127.0.0.1:8055/albums/8). Try [its JSON representation](http://127.0.0.1:8055/albums/8/data) in another tab. Both URLs identify record 8. Neither needs a selection held in browser memory.

Find `routes()` in [app/main.blood](app/main.blood). The outer group supplies `/albums` and the inner group supplies `/:id`. A final `item.form("/edit", "edit")` creates two named routes at one address.

| Request | Route name | Result |
| --- | --- | --- |
| `GET /albums/8` | `albums.item.show` | HTML detail page |
| `GET /albums/8/data` | `albums.item.data` | JSON data |
| `GET /albums/8/edit` | `albums.item.edit.index` | Edit form |
| `POST /albums/8/edit` | `albums.item.edit.action` | Save or redisplay |
| `GET /albums/8/delete` | `albums.item.delete.index` | Confirmation page |
| `POST /albums/8/delete` | `albums.item.delete.action` | Remove the current version |

The [link helper](app/pages.blood) uses `Router.href` with a named parameter. The same map builds the destination after a save. This follows the named route and form patterns in [Remix 3.5](https://docs.remix.run/).

## 2. Keep invalid input

Choose **Edit album**, change the title and set the year to `1400`. Submit the form. The response is HTTP 422. The changed title stays in the field and the year has a specific error. Refresh the JSON tab to confirm the saved title is unchanged.

![The album editor with its jacket preview and eight artwork options](docs/edit.jpg)

In [app/actions.blood](app/actions.blood), `Catalogue.before` reads the ID once. `with_form` decodes a URL-encoded POST. `submission` checks each field before constructing an album. Plasma supplies `required`, `integer` and `choice`. Sleeve decides that the earliest acceptable year is 1877.

The [editor](app/editor.blood) uses the submitted values for a rejected form, even if the user cleared a field. It escapes text before inserting it into HTML and links each message to the affected control.

## 3. Save and reload

Choose another jacket, enter a valid year and save. Inspect the request in the browser’s Network panel. A successful POST returns HTTP 303 with a Location pointing to the detail page. A refresh repeats the GET. You can disable JavaScript and repeat the edit.

Follow `update_album` in [app/library.blood](app/library.blood). Values are bound separately from the SQL. The statement uses both the ID and version and increments the version on success. The application expects one changed row.

## 4. Catch a stale write

Open the same edit URL in two tabs. Change the artist and save in the first tab. Now change the title and submit the second tab. The old version no longer matches, so Sleeve returns HTTP 409, keeps your draft visible and offers a link to the latest version. Removal checks the same version. The [database tests](app/library_tests.blood) cover both operations.

## 5. Add your own endpoint

Try a plain-text label suitable for a record crate. Inside the `item` group in `app/main.blood`, beside the data route, add this line.

```blood
item.add("GET", "/label", "label")
```

In the `match req.route` block in `app/actions.blood`, beside `albums.item.data`, add an arm. The existing action has already loaded the record or returned a 404.

```blood
"albums.item.label" => .Ok(plasma.text("${album.artist} / ${album.title} (${album.year})")),
```

Save this test as `app/label_tests.blood`. It uses an in-memory copy of the original records.

```blood
namespace app

test "a label belongs to one album and accepts reads only" {
    provide { std.sys.MemFs, std.sys.Clock.Fixed } {
        let .Ok(library) = Library.open(":memory:") else { assert false; return }
        let store = std.sync.Mutex.new<Library>(move library)
        provide { Sleeve(move store) } {
            let router = routes()
            let label = router.fetch(plasma.Request.new("GET", "/albums/8/label"))
            assert label.status == 200
            assert label.body_text() == "The Low Suns / Afterglow (1979)"
            assert router.fetch(plasma.Request.new("GET", "/albums/90/label")).status == 404
            assert router.fetch(plasma.Request.new("POST", "/albums/8/label")).status == 405
        }
    }
}
```

Run `plasma test` and `plasma build`. Refresh [the new label](http://127.0.0.1:8055/albums/8/label) on your development server. Your edited title and artist should appear there. The in-memory test still sees the originals.
