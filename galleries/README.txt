GALLERY MAINTENANCE
===================

OPEN THE LOCAL WEBSITE
In the main website folder, double-click start-local-site.bat. It opens the
website at a local address on this computer. Gallery Maintenance appears only
at that local address. Leave the server window open while using the site; close
it or press Ctrl+C in that window when finished.

EDIT AN EXISTING GALLERY
1. Open Garden Galleries and choose GALLERY MAINTENANCE.
2. Choose a gallery from the list. Galleries needing attention are shown first.
3. Change the name, category, description, cover photo or photo details.
4. Download the gallery details file.
5. Move the downloaded gallery.json into that gallery's folder and replace the older file.
6. In File Explorer, double-click build-galleries.bat in this folder. It cannot be run from the website.
7. Refresh Garden Galleries to see the changes.

ADD A GALLERY
1. In this folder, create a new folder for the gallery.
2. Copy the photos into that new folder.
3. In File Explorer, double-click build-galleries.bat. It creates a starter gallery.json and builds the page.
4. Open Garden Galleries, choose GALLERY MAINTENANCE and select the new gallery at the top of the list.
5. Edit its details, download gallery.json and replace the starter file in the new folder.
6. In File Explorer, double-click build-galleries.bat again, then refresh Garden Galleries.

ADD OR REMOVE PHOTOS
Copy new photos into the gallery folder or remove photos from it, then run
build-galleries.bat. New photos are added to gallery.json with suggested names
and marked for review in Gallery Maintenance.

ADD A VIDEO TO A GALLERY
Copy an MP4, WebM or Ogg video into the gallery folder. Add a "videos" list
to gallery.json alongside "photos", with one entry per video, for example:

"videos": [
  {"file": "garden-walk.mp4", "title": "A walk through the garden", "description": ""}
]

Run build-galleries.bat. The gallery page will show a video card that opens
the shared browser video player. The video files stay in the gallery folder.

The folder name determines the gallery's folder and web address. Use a short
folder name with letters, numbers and hyphens. The name visitors see is a
separate setting and can be changed in Gallery Maintenance.
