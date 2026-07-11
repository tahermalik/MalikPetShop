import { Queue } from "bullmq";

// queues/emailQueue.js
import connection from "../config/connection.js";


/// just creation of the empty queues
const mergeCartQueue = new Queue('mergeCartQueue', {
    connection: connection
});

export default mergeCartQueue;