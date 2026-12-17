import express from "express";
import dotenv from "dotenv";   // if using ES modules
import { connectDB } from "./database/database.js";
import cookieParser from "cookie-parser";
import uRouter from "./routers/userRoutes.js";
import pRouter from "./routers/productRoutes.js";
import feedbackRouter from "./routers/feedbackRoutes.js";
import cRouter from "./routers/couponRoutes.js";
import cors from "cors";
import cron from "node-cron";
import Coupon from "./schema/couponSchema.js";
import cartRouter from "./routers/cartRoutes.js";
import { fileURLToPath } from "url";
import path from "path"
import offerRouter from "./routers/offerRoutes.js";
import Offer from "./schema/offerSchema.js";
import ForgotPassword from "./schema/forgotPassword.js";
import Product from "./schema/productSchema.js";
import Cart from "./schema/cartSchema.js";
import mongoose from "mongoose";
import http from "http";
import cookie from "cookie";
import jwt from "jsonwebtoken";
import { initSocket } from "./socket.js";

// importing the worker so that they can listen for the job in the respective queue
import emailWorker from "./workers/emailWorker.js";
import generalWorker from "./workers/generalWorker.js";
import orderWorker from "./workers/orderWorker.js";
import orderRouter from "./routers/orderRoutes.js";
import cartQueueWorker from "./workers/cartQueueWorker.js";


const app = express();

/// now the server can handle http + WebSocket
const server = http.createServer(app);
const io = initSocket(server);

// middleware
io.use((socket, next) => {
    try {
        const rawCookie = socket.handshake.headers.cookie;

        if (!rawCookie) {
            return next(new Error("No cookies found"));
        }

        // Parse cookies
        const parsedCookies = cookie.parse(rawCookie);

        const token = parsedCookies.token;

        if (!token) {
            return next(new Error("No token found"));
        }

        // Verify token
        const decoded = jwt.verify(token, process.env.JWT_SECRET);

        socket.userId = decoded.id;

        next();
    } catch (err) {
        console.log("Socket auth error:", err);
        next(new Error("Authentication failed"));
    }
});

app.use(cors({
  origin: ["http://localhost:5173","http://localhost:5174", "https://malikpetshop.onrender.com", "https://malik-pet-shop-git-main-taher-maliks-projects.vercel.app", "https://malik-pet-shop-iu40gnfxf-taher-maliks-projects.vercel.app","https://malik-pet-shop-main.vercel.app","https://malik-pet-shop-main-irrlw7uzk-taher-maliks-projects.vercel.app","https://malik-pet-shop.vercel.app"],  // React frontend URL

  credentials: true,                 // if you use cookies or auth
  methods: ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"], // allowed methods
  allowedHeaders: ["Content-Type", "Authorization", "X-Requested-With"] // allowed headers
}));



// ✅ Serve static images
const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
app.use("/uploads", express.static(path.join(__dirname, "uploads")));

dotenv.config({
  path: "../.env"
})

//// establishing the connection to the DB
connectDB()


///// deleting the expired coupons, offers & OTP
cron.schedule("0 * * * *", async () => {
  try {
    const now = new Date();
    const resultCoupon = await Coupon.deleteMany({
      couponEndDate: { $lt: now } // expired coupons
    });

    const resultOffer = await Offer.deleteMany({
      offerEndDate: { $lt: now } // expired offer
    })

    const resultOTP = await ForgotPassword.deleteMany({
      expiryDate: { $lt: now } /// expired OTP
    })

    if (resultCoupon.deletedCount > 0) {
      console.log(`🧹 Deleted ${resultCoupon.deletedCount} expired coupons at ${now.toISOString()}`);
    }

    if (resultOffer.deletedCount > 0) {
      console.log(`🧹 Deleted ${resultOffer.deletedCount} expired offer at ${now.toISOString()}`);
    }

    if (resultOTP.deletedCount > 0) {
      console.log(`🧹 Deleted ${resultOTP.deletedCount} expired OTP at ${now.toISOString()}`);
    }
  } catch (error) {
    console.error("Error deleting expired coupons or offer or OTP:", error);
  }
});

//// cron for the product's presence expiry
cron.schedule("*/30 * * * *", async () => {
  try {
    const now = new Date();
    const RESERVATION_PERIOD = 60 * 60 * 1000; // 1 hour


    const carts = await Cart.find({
      "products.reservedAt": { $lt: new Date(now.getTime() - RESERVATION_PERIOD) }
    });

    for (const cart of carts) {
      let session;
      try {
        let updated = false;
        session = await mongoose.startSession();
        await session.startTransaction();
        for (let i = cart.products.length - 1; i >= 0; i--) {
          const item = cart.products[i];
          if (now - item.reservedAt > RESERVATION_PERIOD) {
            await Product.updateOne(
              { _id: item.productId , [`$reservedStock.${item?.productVariation}`]:{$gte:item?.productQuantity}},
              { $inc: { [`reservedStock.${item.productVariation}`]: -item.productQuantity } }
            ).session(session);


            cart.products.splice(i, 1);
            console.log(`${item.productId} released from ${cart?._id} `);
            updated = true;
          }
        }


        if (updated) await cart.save({ session });
        await session.commitTransaction();
      } catch (error) {
        if (session) await session.abortTransaction();

      } finally {
        if (session) await session.endSession();
      }
    }
  } catch (error) {
    console.error("Error releasing expired reservations:", error);
  }
});

//// cron for the cart that has no products in it; runs in every 30 minute
cron.schedule("*/30 * * * *", async () => {
  try {
    const THRESHOLD = new Date(Date.now() - 15 * 60 * 1000);

    /// deletes only the guest cart with zero products and is not updated past 15 min
    await Cart.deleteMany({
      guestId: { $exists: true },
      products: { $size: 0 },
      updatedAt: { $lt: THRESHOLD }
    });

    console.log("✅ Released empty guest carts");
  } catch (error) {
    console.error("Error releasing empty carts:", error);
  }
});

/// to parse the HTTP request
app.use(express.urlencoded({ extended: true }));

//// if the data is sent in json format
app.use(express.json());
app.use(cookieParser())

/// just to check the health
app.get("/", (req, res) => {
  res.status(200).json({ message: "Backend is working 🚀" });
})

app.use("/user", uRouter)
app.use("/product", pRouter)
app.use("/feedback", feedbackRouter)
app.use("/coupon", cRouter)
app.use("/cart", cartRouter)
app.use("/offer", offerRouter)
app.use("/order", orderRouter)
app.use("/demo", uRouter)

server.listen(process.env.PORT_NUM, () => 
  console.log(`Server running on port ${process.env.PORT_NUM}`)
);

io.on("connection", (socket) => {
  console.log("🔥 User connected:", socket.id);

  // ✅ Join user-specific room
  if (socket.userId) {
    socket.join(socket.userId); // depending upon the userId for each connection a room is created and if room already exists then device is connected to that room
    console.log(`✅ User ${socket.userId} joined room`);
  }

  socket.on("disconnect", () => {
    console.log("❌ User disconnected:", socket.id);
  });
});