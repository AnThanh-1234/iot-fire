/* Service worker nhan thong bao day khi tab dong / may khoa. */
importScripts("https://www.gstatic.com/firebasejs/10.14.1/firebase-app-compat.js");
importScripts("https://www.gstatic.com/firebasejs/10.14.1/firebase-messaging-compat.js");
importScripts("/firebase-config.js");

if (self.FIRE_APP && self.FIRE_APP.firebase.apiKey) {
  firebase.initializeApp(self.FIRE_APP.firebase);
  // Tin co phan "notification" -> SDK tu hien. tag = ma su co -> cung su co chi 1 thong bao.
  firebase.messaging();
}

// Du phong khi bam vao thong bao khong co link (SDK tu xu ly neu co fcm_options.link).
self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  event.waitUntil(
    clients.matchAll({ type: "window", includeUncontrolled: true }).then((list) => {
      for (const c of list) if ("focus" in c) return c.focus();
      return clients.openWindow("/");
    })
  );
});
