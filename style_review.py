"""Open a STYLE TEST review card in the Studio app (owner 2026-12-14).

A style test is one video that shows a new look. It appears in the app's Review list with the normal Approve / Skip
buttons, but review_decide.py treats it differently from a normal Short:
  * Approve  -> records the style in publish/style-approvals.json and closes the card. The test video itself is NOT posted.
                After that the daily run is switched to the style (docs/SHELFMADE-WHITEBOARD-TESTS.md, "The switch").
  * Skip     -> closes the card; nothing changes.
The autopilot never decides a style-test card (label style-test), and review_publish never auto-approves it
(it is not a release, so it never goes through review_publish at all).

Usage: python style_review.py <video_url.mp4> <style_key> <title> [notes] [brand: shelfmade (default) or mindlore]
"""
import json, subprocess, sys

REPO = 'zerenaod-ux/shelfmade-dashboard'


def main(url, style, title, notes='', brand='shelfmade'):
    data = {'kind': 'style', 'style': style, 'brand': brand, 'title': title, 'url': url}
    name = {'mindlore': 'MindLore'}.get(brand, 'ShelfMade')
    body = ('## Style test: %s\n\n'
            '**Approve = make this the daily %s style. This test video itself is NOT posted.** Skip = keep the current style.\n\n'
            '**Video:** %s\n\n**Title:** %s\n\n%s\n\n---\n'
            'Approve records the style choice. From then on, new %s Shorts are made in this style and post before older-style videos still waiting.\n\n'
            '<!--DATA %s DATA-->' % (style, name, url, title, notes, name, json.dumps(data)))
    # REST only (gh GraphQL is not available from some sessions)
    for lb, col in (('style-test', '8E44AD'), ('review', 'FBCA04'), ('checks-ok', '0E8A16')):
        subprocess.run(['gh', 'api', f'repos/{REPO}/labels', '-f', f'name={lb}', '-f', f'color={col}'], capture_output=True)
    out = subprocess.run(['gh', 'api', f'repos/{REPO}/issues', '-f', ('title=Review ML: STYLE TEST ' if brand == 'mindlore' else 'title=Review SHORT: STYLE TEST ') + title[:60], '-f', f'body={body}',
                          '-f', 'labels[]=review', '-f', 'labels[]=style-test', '-f', 'labels[]=checks-ok', '-q', '.html_url'],
                         capture_output=True, text=True, check=True)
    print(out.stdout.strip())


if __name__ == '__main__':
    main(*sys.argv[1:6])
