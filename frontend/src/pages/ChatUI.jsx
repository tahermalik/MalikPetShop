import { useState, useRef, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useDispatch, useSelector } from "react-redux";
import toast from "react-hot-toast";
import { setMessages } from "../redux/slices/chatSlice";
import axios from "axios";
import { RECCOMEND_ENDPOINT, USER_ENDPOINTS } from "./endpoints";
import { useNavigate } from "react-router-dom";

export default function ChatUI(props) {
  const dispatch = useDispatch();
  const navigate = useNavigate()
  const messages = useSelector((state) => state?.chat?.messages);
  const [input, setInput] = useState("");
  const messagesEndRef = useRef(null);


  const sendMessage = async () => {
    if (!input.trim()) return toast.error("You can't ask empty questions!");

    dispatch(setMessages({ role: "user", text: input }));
    /// willl send data to node server and from there to python server
    // const response = await axios.post(`${USER_ENDPOINTS}/recommendProducts`, { userQuery: input }, { withCredentials: true })

    /// directly making call to the python server
    let response = await axios.post(`${RECCOMEND_ENDPOINT}/chat`, { userQuery: input }, { withCredentials: true })
    const resultArray = response?.data
    // console.log(resultArray)
    // console.log("recommended products"+resultArray.length)

    const recommendedProductsObj = {
      role: "bot",
      text: "Here are some usefull recommendations!!!",
      products: [],
      type: "recommend"
    }

    const adviceObj = {
      role: "bot",
      text: "Here is a usefull Advice!!!",
      advice: {},
      type: "advice"
    }
    console.log(resultArray)
    if (resultArray.length >= 5) {
      for (let i = 0; i < resultArray.length - 1; i++) {

        recommendedProductsObj["products"].push(
          {
            name: `${resultArray[i]["productName"]}`,
            desc: `${resultArray[i]["description"]}`,
            productId: `${resultArray[i]["product_id"]}`,
            productData: resultArray[i]
          }
        )
      }

      dispatch(setMessages(recommendedProductsObj))
    } else {
      adviceObj["advice"] = resultArray[0]
      dispatch(setMessages(adviceObj))
    }
    setInput("");
  };

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);


  return (
    <div className="h-full bg-blue-50 flex flex-col rounded-3xl">
      <div className="w-full bg-white rounded-3xl shadow-2xl flex flex-col overflow-hidden h-[80vh]" data-lenis-prevent>

        {/* Header */}
        <div className="px-6 py-4 text-blue-800 font-semibold text-lg bg-blue-100 shadow-md">
          MalikPetShop Assistant 🐶🐱
        </div>

        {/* Messages */}
        <div className="flex-1 p-6 space-y-4 overflow-y-auto bg-blue-50 flex flex-col scrollbar-hide">
          <AnimatePresence>
            {messages?.map((msg, i) => (
              <motion.div
                key={i}
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.25 }}
                className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}
              >
                <div className={`max-w-[80%] px-4 py-3 rounded-2xl shadow-md ${msg.role === "user" ? "bg-blue-300 text-blue-900" : "bg-white text-blue-800"
                  }`}
                >
                  {/* if the object contains text in it */}
                  {msg.text && <p>{msg.text}</p>}

                  {/* if the it is product recommendation */}
                  {msg.products && (
                    <div className="mt-3 space-y-3">
                      {msg.products.map((p) => (
                        <div
                          key={p.id}
                          className="flex flex-col p-3 rounded-xl bg-blue-50 shadow hover:shadow-lg transition-all duration-300 border border-blue-100"
                        >
                          <div className="flex justify-between items-center">
                            <p className="font-semibold text-blue-900">{p.name}</p>
                          </div>
                          <p className="text-sm text-blue-800 mt-1">{p.desc}</p>
                          <div onClick={(e) => { e.stopPropagation(); navigate("/SingleProductDisplay", { state: p.productId }); props?.setOpen(false) }} className="mt-2 px-3 py-1 bg-blue-400 text-white rounded-lg hover:bg-blue-300 font-medium transition w-fit">
                            View Product →
                          </div>
                        </div>
                      ))}
                    </div>
                  )}

                  {msg.type === "advice" && (
                    <div className="mt-3 space-y-3">
                      <div className="flex flex-col p-3 rounded-xl bg-blue-50 shadow hover:shadow-lg transition-all duration-300 border border-blue-100">

                        {/* Summary */}
                        <p className="font-semibold text-blue-900">
                          {msg.advice["summary"]}
                        </p>

                        {/* Advice */}
                        <p className="text-sm text-blue-800 mt-2 leading-relaxed">
                          {msg.advice["advice"]}
                        </p>

                        {/* Not covered */}
                        {msg.advice["not_covered"] && (
                          <div className="mt-3 px-3 py-2 rounded-lg bg-white border-l-4 border-blue-300 text-sm text-blue-700">
                            <span className="block text-xs font-semibold uppercase tracking-wide text-blue-400 mb-0.5">
                              Not covered
                            </span>
                            {msg.advice["not_covered"]}
                          </div>
                        )}

                        {/* Sufficient context */}
                        {msg.advice["sufficient_context"] && (
                          <p className="mt-2 text-xs text-blue-500 italic">
                            {msg.advice["sufficient_context"]}
                          </p>
                        )}
                      </div>
                    </div>
                  )}

                </div>
              </motion.div>
            ))}
          </AnimatePresence>
          <div ref={messagesEndRef} />

        </div>

        {/* Input */}
        <div className="p-4 bg-blue-100 flex gap-3">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && sendMessage()}
            placeholder="Ask for pet food, toys, grooming…"
            className="flex-1 px-4 py-3 rounded-xl bg-white focus:outline-none shadow-inner"
          />
          <button
            onClick={sendMessage}
            className="px-6 py-3 rounded-xl bg-blue-400 text-white font-semibold shadow hover:bg-blue-300 active:scale-95 transition"
          >
            Send
          </button>
        </div>


      </div>
    </div>
  );
}