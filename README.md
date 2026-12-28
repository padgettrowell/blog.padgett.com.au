# Infrequently Updated

Padgett Rowell's blog, for [blog.padgett.com.au](https://blog.padgett.com.au). It is a static site built with [Hugo](https://gohugo.io), using its own small templates and no theme.

The About page is `content/about.md`. The feed, with every post in full, is at `/feed.xml`.

## Write a post

Add a Markdown file to `content/posts/`, named with the date and the words you want in the address:

`content/posts/2027-02-14-my-new-post.md`

```markdown
---
title: My new post
date: 2027-02-14
---

The text goes here.
```

That post's address will be `/2027/my-new-post/`. The year comes from `date`, and the rest from the file name.

- If a post has images, make a folder with that name instead. Put the text in it as `index.md`, with the images beside it.
- Add `draft: true` under the date to keep a post off the site until it's ready.
- For a series, add the same series name and a part number to each post. The margin then links the parts together:

  ```yaml
  params:
    series: How to engage a software development company
    part: 2
  ```

- A post dated in the future doesn't appear until the site is next built after that date.

## Preview

```sh
hugo server --buildDrafts
```

Open <http://localhost:1313>. The page updates as you save.

## Publish

Run the checks, then push to `main`:

```sh
python3 -m unittest discover tests
```

GitHub runs the same checks on every push. If one fails, nothing is published and the live site stays as it was.

**Publishing is off until launch.** To switch it on, set the repository variable `PUBLISH_SITE` to `true`, then push or run the workflow by hand.

## Hugo's version

The version is locked in `.hugo-version`, and the checks refuse to run with any other. On a Mac, `brew pin hugo` stops Homebrew from upgrading it. To upgrade on purpose:

1. Run `brew unpin hugo && brew upgrade hugo && brew pin hugo`.
2. Put the new version in `.hugo-version`, and its checksum in `.github/workflows/site.yaml`.
3. Run the checks and preview the site before pushing.
