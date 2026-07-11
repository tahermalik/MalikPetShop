// workers/cartQueueWorker.js
import { Worker } from 'bullmq';
import connection from '../config/connection.js';
import { mergeCartItems } from '../controllers/cartController.js';


const cartQueueWorker = new Worker('mergeCartQueue', async (job) => {

    // job.name  → what type of job it is
    // job.data  → the data you passed when adding to queue
    if (job.name === 'mergeCartItems') {
        const { userId, guestId } = job.data;
        await mergeCartItems(userId, guestId);
    }

}, {
    connection: connection,
    concurrency: 5,       // how many jobs to process at once
    attempts: 3,          // retry 3 times if fails
    backoff: {
        type: 'exponential',
        delay: 2000       // 2s, 4s, 8s
    }
});

cartQueueWorker.on('completed', (job) => {
    console.log(`Merger job ${job.id} completed`);
});

cartQueueWorker.on('failed', (job, err) => {
    console.log(`Merger job ${job.id} failed: ${err.message}`);
});

export default cartQueueWorker;