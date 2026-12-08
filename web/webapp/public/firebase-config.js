// Dien cau hinh du an Firebase cua ban (Firebase console > Project settings > Your apps > Web app).
// De TRONG apiKey + mo tren localhost -> trang tu dung Firebase Emulator (chay thu khong can tai khoan).
self.FIRE_APP = {
  firebase: {
    apiKey: "AIzaSyDbXcsl3zlLBqc4K4JNr0RIYzRPo4bAE4E",
    authDomain: "fire-turret.firebaseapp.com",
    databaseURL: "https://fire-turret-default-rtdb.asia-southeast1.firebasedatabase.app",          // https://<du-an>-default-rtdb.asia-southeast1.firebasedatabase.app
    projectId: "fire-turret",
    storageBucket: "fire-turret.firebasestorage.app",
    messagingSenderId: "381997034921",
    appId: "1:381997034921:web:e367bd7c9c2efda03168b8",
  },
  vapidKey: "BDw1xfpJdyey9r7X-5iYqd_3fXeh8Xv3Xm4XAiPzmaOX3r1MMsLgVBbJ7U6LTjBnVtblYbhnt867O68D_orFyvE",               // Project settings > Cloud Messaging > Web Push certificates > Key pair
  deviceId: "turret1",        // trung voi device_id trong firebase_config.json tren Pi
  deviceName: "Vòi phun phòng thí nghiệm",
};
