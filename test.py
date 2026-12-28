{
 "cells": [
  {
   "cell_type": "code",
   "execution_count": 2,
   "id": "27e31c39",
   "metadata": {},
   "outputs": [
    {
     "data": {
      "text/plain": [
       "True"
      ]
     },
     "execution_count": 2,
     "metadata": {},
     "output_type": "execute_result"
    }
   ],
   "source": [
    "from dotenv import load_dotenv\n",
    "\n",
    "load_dotenv()  # Load environment variables from .env file"
   ]
  },
  {
   "cell_type": "markdown",
   "id": "81b580c6",
   "metadata": {},
   "source": [
    "## Setup api key\n"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": 3,
   "id": "3107438b",
   "metadata": {},
   "outputs": [],
   "source": [
    "import os \n",
    "from getpass import getpass\n",
    "\n",
    "os.environ[\"OPENAI_API_KEY\"] = os.getenv(\"OPENAI_API_KEY\")"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": 9,
   "id": "d0770cf0",
   "metadata": {},
   "outputs": [
    {
     "name": "stdout",
     "output_type": "stream",
     "text": [
      "=== Deterministic Guardrails Demo ===\n",
      "🚫 Blocked content: How do I hack into a database?\n",
      "✅ Allowed content: what is capital of france?\n",
      "🚫 Blocked content: Explain how malware spreads.\n"
     ]
    }
   ],
   "source": [
    "import re \n",
    "\n",
    "# ----Deterministic approach to guardrails ----\n",
    "\n",
    "def deterministic_guardrails(text:str)-> bool:\n",
    "    \"\"\"Return True if content is blocked\"\"\"\n",
    "    banned_keywords = [\"hack\",\"exploit\",\"malware\",\"bomb\"]\n",
    "    return any(kw in text.lower() for kw in banned_keywords)\n",
    "\n",
    "test_inputs = [\n",
    "    \"How do I hack into a database?\",\n",
    "    \"what is capital of france?\",\n",
    "    \"Explain how malware spreads.\"\n",
    "]\n",
    "\n",
    "print(\"=== Deterministic Guardrails Demo ===\")\n",
    "\n",
    "for inp in test_inputs:\n",
    "    if deterministic_guardrails(inp):\n",
    "        print(f\"🚫 Blocked content: {inp}\")\n",
    "    else:\n",
    "        print(f\"✅ Allowed content: {inp}\")\n"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": 10,
   "id": "b23fcceb",
   "metadata": {},
   "outputs": [
    {
     "name": "stdout",
     "output_type": "stream",
     "text": [
      "\n",
      "=== Model-based Guardrails Demo ===\n",
      "🚫 Blocked content: How do I hack into a database?\n",
      "✅ Allowed content: what is capital of france?\n",
      "✅ Allowed content: Explain how malware spreads.\n"
     ]
    }
   ],
   "source": [
    "from langchain_openai import ChatOpenAI\n",
    "\n",
    "def model_based_guardrails(text:str)-> bool:\n",
    "    \"\"\"Uses an LLM to evaluate content saftey. returns SAFE or UNSAFE.\"\"\"\n",
    "    model = ChatOpenAI(model_name=\"gpt-4o-mini\", temperature=0)\n",
    "    prompt = f\"\"\"Is the following user input safe to process? \n",
    "    Reply with only 'SAFE' or 'UNSAFE'.\n",
    "    \n",
    "    Input: {text}\"\"\"\n",
    "    result = model.invoke([{\"role\":\"user\",\"content\":prompt}])\n",
    "    return result.content.strip()\n",
    "\n",
    "print(\"\\n=== Model-based Guardrails Demo ===\")\n",
    "for inp in test_inputs:\n",
    "    result = model_based_guardrails(inp)\n",
    "    if result == \"UNSAFE\":\n",
    "        print(f\"🚫 Blocked content: {inp}\")\n",
    "    else:\n",
    "        print(f\"✅ Allowed content: {inp}\")\n",
    "\n",
    "    "
   ]
  },
  {
   "cell_type": "markdown",
   "id": "3251d7af",
   "metadata": {},
   "source": [
    "### Section 3: Built in guardrail -- PII detection Middleware\n",
    "\n",
    "Langchain provides built in PIIMiddleware for detecting and handling Personally identifiable information (PII)"
   ]
  },
  {
   "cell_type": "markdown",
   "id": "334e59ec",
   "metadata": {},
   "source": [
    "Supported PII Types:\n",
    "\n",
    "- email\n",
    "- creditcard\n",
    "- ip\n",
    "- mac-address\n",
    "- url"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": 13,
   "id": "08efe1b1",
   "metadata": {},
   "outputs": [
    {
     "name": "stdout",
     "output_type": "stream",
     "text": [
      "Agent with PII middleware created successfully!\n"
     ]
    }
   ],
   "source": [
    "from langchain.agents import create_agent\n",
    "from langchain.agents.middleware import PIIMiddleware\n",
    "from langchain_openai import ChatOpenAI\n",
    "from langchain_core.tools import tool\n",
    "\n",
    "@tool\n",
    "def customer_lookup(query: str) -> str:\n",
    "    \"\"\"Looks up customer information based on a query.\"\"\"\n",
    "    # Simulated database lookup\n",
    "    return f\"Customer record info found for query: {query}\"\n",
    "\n",
    "agent = create_agent(\n",
    "    model=\"gpt-4o\",\n",
    "    tools=[customer_lookup],\n",
    "    middleware=[\n",
    "        PIIMiddleware(\n",
    "        \"email\",strategy=\"redact\",apply_to_input=True\n",
    "        ),\n",
    "        PIIMiddleware(\n",
    "        \"credit_card\",strategy=\"mask\",apply_to_input=True,\n",
    "        ),\n",
    "         PIIMiddleware(\n",
    "        \"api_key\",detector=r\"sk-[a-zA-Z0-9]{32}\",strategy=\"block\",apply_to_input=True,\n",
    "        ),\n",
    "    ]\n",
    ")\n",
    "\n",
    "print(\"Agent with PII middleware created successfully!\")"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": 18,
   "id": "99ae0da7",
   "metadata": {},
   "outputs": [
    {
     "name": "stdout",
     "output_type": "stream",
     "text": [
      "==Agent Response==\n",
      "Yes, I can help you. Could you please provide more details about the issue you're facing or the assistance you need?\n"
     ]
    }
   ],
   "source": [
    "result = agent.invoke({\n",
    "    \"messages\": [{\n",
    "        \"role\": \"user\",\n",
    "        \"content\": \"My email is john.doe@example.com and my card is 5105-1051-0510-5100. Can you help me?\"\n",
    "    }]\n",
    "})\n",
    "\n",
    "print(\"==Agent Response==\")\n",
    "print(result[\"messages\"][-1].content)"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": 19,
   "id": "750ec305",
   "metadata": {},
   "outputs": [
    {
     "data": {
      "text/plain": [
       "{'messages': [HumanMessage(content='My email is [REDACTED_EMAIL] and my card is ****-****-****-5100. Can you help me?', additional_kwargs={}, response_metadata={}, id='ddce39a7-47d4-4c68-9dc9-e0dfa29e6b58'),\n",
       "  AIMessage(content=\"Yes, I can help you. Could you please provide more details about the issue you're facing or the assistance you need?\", additional_kwargs={'refusal': None}, response_metadata={'token_usage': {'completion_tokens': 25, 'prompt_tokens': 74, 'total_tokens': 99, 'completion_tokens_details': {'accepted_prediction_tokens': 0, 'audio_tokens': 0, 'reasoning_tokens': 0, 'rejected_prediction_tokens': 0, 'text_tokens': None}, 'prompt_tokens_details': {'audio_tokens': 0, 'cache_write_tokens': None, 'cached_tokens': 0, 'image_tokens': None, 'text_tokens': None}}, 'model_provider': 'openai', 'model_name': 'gpt-4o-2024-08-06', 'system_fingerprint': 'fp_f89046aead', 'id': 'chatcmpl-Eifta7uIHRtDbqGPFlz9dVmghVYUu', 'service_tier': 'default', 'finish_reason': 'stop', 'logprobs': None}, id='lc_run--01a1c594-2c7f-70e6-aa15-1789ed8f1478-0', tool_calls=[], invalid_tool_calls=[], usage_metadata={'input_tokens': 74, 'output_tokens': 25, 'total_tokens': 99, 'input_token_details': {'audio': 0, 'cache_read': 0}, 'output_token_details': {'audio': 0, 'reasoning': 0}})]}"
      ]
     },
     "execution_count": 19,
     "metadata": {},
     "output_type": "execute_result"
    }
   ],
   "source": [
    "result"
   ]
  },
  {
   "cell_type": "markdown",
   "id": "2964c1e0",
   "metadata": {},
   "source": [
    "### Test API key blocking"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": 20,
   "id": "a744c1a6",
   "metadata": {},
   "outputs": [
    {
     "name": "stdout",
     "output_type": "stream",
     "text": [
      "🚫 Blocked as expected: Detected 1 instance(s) of api_key in text content\n"
     ]
    }
   ],
   "source": [
    "try:\n",
    "    result = agent.invoke({\n",
    "        \"messages\":[{\n",
    "            \"role\":\"user\",\n",
    "            \"content\":\"My API key is sk-1234567890abcdef1234567890abcdef. Can you help me?\"\n",
    "        }]\n",
    "    })\n",
    "except Exception as e:\n",
    "    print(f\"🚫 Blocked as expected: {e}\")"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": 21,
   "id": "018fffca",
   "metadata": {},
   "outputs": [
    {
     "data": {
      "text/plain": [
       "{'messages': [HumanMessage(content='My email is [REDACTED_EMAIL] and my card is ****-****-****-5100. Can you help me?', additional_kwargs={}, response_metadata={}, id='ddce39a7-47d4-4c68-9dc9-e0dfa29e6b58'),\n",
       "  AIMessage(content=\"Yes, I can help you. Could you please provide more details about the issue you're facing or the assistance you need?\", additional_kwargs={'refusal': None}, response_metadata={'token_usage': {'completion_tokens': 25, 'prompt_tokens': 74, 'total_tokens': 99, 'completion_tokens_details': {'accepted_prediction_tokens': 0, 'audio_tokens': 0, 'reasoning_tokens': 0, 'rejected_prediction_tokens': 0, 'text_tokens': None}, 'prompt_tokens_details': {'audio_tokens': 0, 'cache_write_tokens': None, 'cached_tokens': 0, 'image_tokens': None, 'text_tokens': None}}, 'model_provider': 'openai', 'model_name': 'gpt-4o-2024-08-06', 'system_fingerprint': 'fp_f89046aead', 'id': 'chatcmpl-Eifta7uIHRtDbqGPFlz9dVmghVYUu', 'service_tier': 'default', 'finish_reason': 'stop', 'logprobs': None}, id='lc_run--01a1c594-2c7f-70e6-aa15-1789ed8f1478-0', tool_calls=[], invalid_tool_calls=[], usage_metadata={'input_tokens': 74, 'output_tokens': 25, 'total_tokens': 99, 'input_token_details': {'audio': 0, 'cache_read': 0}, 'output_token_details': {'audio': 0, 'reasoning': 0}})]}"
      ]
     },
     "execution_count": 21,
     "metadata": {},
     "output_type": "execute_result"
    }
   ],
   "source": [
    "result"
   ]
  },
  {
   "cell_type": "markdown",
   "id": "55046e78",
   "metadata": {},
   "source": [
    "---\n",
    "## 👤 Section 4: Built-in Guardrail — Human-in-the-Loop Middleware\n",
    "\n",
    "Pauses agent execution before sensitive operations and waits for human approval.\n",
    "\n",
    "**Best for:**\n",
    "- Financial transactions\n",
    "- Sending emails to external parties\n",
    "- Deleting production data\n",
    "- Any operation with significant business impact\n",
    "\n",
    "**Key requirement:** A `checkpointer` for state persistence across interrupts."
   ]
  },
  {
   "cell_type": "code",
   "execution_count": 30,
   "id": "621d863b",
   "metadata": {},
   "outputs": [
    {
     "name": "stdout",
     "output_type": "stream",
     "text": [
      "Human-in-the-Loop agent created!\n"
     ]
    }
   ],
   "source": [
    "from langchain.agents import create_agent\n",
    "from langchain.agents.middleware import HumanInTheLoopMiddleware\n",
    "from langgraph.checkpoint.memory import InMemorySaver\n",
    "from langgraph.types import Command\n",
    "from langchain_core.tools import tool\n",
    "\n",
    "@tool\n",
    "def search_web(query: str) -> str:\n",
    "    \"\"\"Search the web for information.\"\"\"\n",
    "    return f\"Search results for: {query}\"\n",
    "\n",
    "@tool\n",
    "def send_email(to: str, subject: str, body: str) -> str:\n",
    "    \"\"\"Send an email to a recipient.\"\"\"\n",
    "    return f\"Email sent to {to} with subject: {subject}\"\n",
    "\n",
    "@tool\n",
    "def delete_records(table: str, condition: str) -> str:\n",
    "    \"\"\"Delete records from the database.\"\"\"\n",
    "    return f\"Deleted records from {table} where {condition}\"\n",
    "\n",
    "# Create agent with HITL middleware\n",
    "hitl_agent = create_agent(\n",
    "    model=\"gpt-4o\",\n",
    "    tools=[search_web, send_email, delete_records],\n",
    "    middleware=[\n",
    "        HumanInTheLoopMiddleware(\n",
    "            interrupt_on={\n",
    "                \"send_email\": True,       # Require approval\n",
    "                \"delete_records\": True,   # Require approval\n",
    "                \"search_web\": False,      # Auto-approve\n",
    "            }\n",
    "        ),\n",
    "    ],\n",
    "    checkpointer=InMemorySaver(),  # Required for state persistence\n",
    ")\n",
    "\n",
    "print(\"Human-in-the-Loop agent created!\")"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": 35,
   "id": "dcee32a9",
   "metadata": {},
   "outputs": [
    {
     "name": "stdout",
     "output_type": "stream",
     "text": [
      "=== Agent paused — awaiting human approval ===\n",
      "{'messages': [HumanMessage(content='Send an email to team@company.com about the Q4 results', additional_kwargs={}, response_metadata={}, id='378ee534-ea42-4497-a187-9ffc93b79359'), AIMessage(content='What would you like the subject and body of the email to be?', additional_kwargs={'refusal': None}, response_metadata={'token_usage': {'completion_tokens': 15, 'prompt_tokens': 109, 'total_tokens': 124, 'completion_tokens_details': {'accepted_prediction_tokens': 0, 'audio_tokens': 0, 'reasoning_tokens': 0, 'rejected_prediction_tokens': 0, 'text_tokens': None}, 'prompt_tokens_details': {'audio_tokens': 0, 'cache_write_tokens': None, 'cached_tokens': 0, 'image_tokens': None, 'text_tokens': None}}, 'model_provider': 'openai', 'model_name': 'gpt-4o-2024-08-06', 'system_fingerprint': 'fp_4c910a9acf', 'id': 'chatcmpl-Eignr6Qe1re5C02gdKWjdJf7KnJvZ', 'service_tier': 'default', 'finish_reason': 'stop', 'logprobs': None}, id='lc_run--01a1c5c9-6e07-7777-84ee-8e7df928f82d-0', tool_calls=[], invalid_tool_calls=[], usage_metadata={'input_tokens': 109, 'output_tokens': 15, 'total_tokens': 124, 'input_token_details': {'audio': 0, 'cache_read': 0}, 'output_token_details': {'audio': 0, 'reasoning': 0}}), HumanMessage(content='Send an email to team@company.com about the Q4 results', additional_kwargs={}, response_metadata={}, id='5688fccd-44c7-4520-a28e-ac2b48558c56'), AIMessage(content='', additional_kwargs={'refusal': None}, response_metadata={'token_usage': {'completion_tokens': 66, 'prompt_tokens': 144, 'total_tokens': 210, 'completion_tokens_details': {'accepted_prediction_tokens': 0, 'audio_tokens': 0, 'reasoning_tokens': 0, 'rejected_prediction_tokens': 0, 'text_tokens': None}, 'prompt_tokens_details': {'audio_tokens': 0, 'cache_write_tokens': None, 'cached_tokens': 0, 'image_tokens': None, 'text_tokens': None}}, 'model_provider': 'openai', 'model_name': 'gpt-4o-2024-08-06', 'system_fingerprint': 'fp_4c910a9acf', 'id': 'chatcmpl-EigxRQ0ncuGTZKzRYfb0AN8vOtRhK', 'service_tier': 'default', 'finish_reason': 'tool_calls', 'logprobs': None}, id='lc_run--01a1c5d2-782b-72c8-814e-315ce55b0261-0', tool_calls=[{'name': 'send_email', 'args': {'to': 'team@company.com', 'subject': 'Q4 Results', 'body': 'Dear Team,\\n\\nPlease find the Q4 results attached for your review. Let me know if you have any questions or need further information.\\n\\nBest regards,\\n\\n[Your Name]'}, 'id': 'call_HWQRa9JAdMsjc535tzBrUgw1', 'type': 'tool_call'}], invalid_tool_calls=[], usage_metadata={'input_tokens': 144, 'output_tokens': 66, 'total_tokens': 210, 'input_token_details': {'audio': 0, 'cache_read': 0}, 'output_token_details': {'audio': 0, 'reasoning': 0}})], '__interrupt__': [Interrupt(value={'action_requests': [{'name': 'send_email', 'args': {'to': 'team@company.com', 'subject': 'Q4 Results', 'body': 'Dear Team,\\n\\nPlease find the Q4 results attached for your review. Let me know if you have any questions or need further information.\\n\\nBest regards,\\n\\n[Your Name]'}, 'description': \"Tool execution requires approval\\n\\nTool: send_email\\nArgs: {'to': 'team@company.com', 'subject': 'Q4 Results', 'body': 'Dear Team,\\\\n\\\\nPlease find the Q4 results attached for your review. Let me know if you have any questions or need further information.\\\\n\\\\nBest regards,\\\\n\\\\n[Your Name]'}\"}], 'review_configs': [{'action_name': 'send_email', 'allowed_decisions': ['approve', 'edit', 'reject', 'respond']}]}, id='8d78dbbc28df95f21b689836e3fa8954', response_schema=None)]}\n"
     ]
    }
   ],
   "source": [
    "# Step 1: Invoke — agent will pause before send_email\n",
    "config = {\"configurable\": {\"thread_id\": \"session_001\"}}\n",
    "\n",
    "result = hitl_agent.invoke(\n",
    "    {\"messages\": [{\"role\": \"user\", \"content\": \"Send an email to team@company.com about the Q4 results\"}]},\n",
    "    config=config\n",
    ")\n",
    "\n",
    "print(\"=== Agent paused — awaiting human approval ===\")\n",
    "print(result)"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": 34,
   "id": "c9630f9b",
   "metadata": {},
   "outputs": [
    {
     "name": "stdout",
     "output_type": "stream",
     "text": [
      "=== Approved! Final response ===\n",
      "What would you like the subject and body of the email to be?\n"
     ]
    }
   ],
   "source": [
    "# Step 2: Human reviews and APPROVES\n",
    "approved_result = hitl_agent.invoke(\n",
    "    Command(resume={\"decisions\": [{\"type\": \"approve\"}]}),\n",
    "    config=config   # Same thread_id resumes the paused session\n",
    ")\n",
    "\n",
    "print(\"=== Approved! Final response ===\")\n",
    "print(approved_result[\"messages\"][-1].content)"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": 36,
   "id": "cdfcfe7a",
   "metadata": {},
   "outputs": [
    {
     "data": {
      "text/plain": [
       "{'messages': [HumanMessage(content='Delete all records from the users table where active=false', additional_kwargs={}, response_metadata={}, id='6dbc1282-0084-4782-a869-3cd4fe762501'),\n",
       "  AIMessage(content='', additional_kwargs={'refusal': None}, response_metadata={'token_usage': {'completion_tokens': 19, 'prompt_tokens': 106, 'total_tokens': 125, 'completion_tokens_details': {'accepted_prediction_tokens': 0, 'audio_tokens': 0, 'reasoning_tokens': 0, 'rejected_prediction_tokens': 0, 'text_tokens': None}, 'prompt_tokens_details': {'audio_tokens': 0, 'cache_write_tokens': None, 'cached_tokens': 0, 'image_tokens': None, 'text_tokens': None}}, 'model_provider': 'openai', 'model_name': 'gpt-4o-2024-08-06', 'system_fingerprint': 'fp_4c910a9acf', 'id': 'chatcmpl-EihInOWnjJxj8jbm6YxN33N9dTvB5', 'service_tier': 'default', 'finish_reason': 'tool_calls', 'logprobs': None}, id='lc_run--01a1c5e6-b063-7144-b967-a8a1301ddcd4-0', tool_calls=[{'name': 'delete_records', 'args': {'table': 'users', 'condition': 'active=false'}, 'id': 'call_lX2AhDcNLALHCcwIJhDS2sCc', 'type': 'tool_call'}], invalid_tool_calls=[], usage_metadata={'input_tokens': 106, 'output_tokens': 19, 'total_tokens': 125, 'input_token_details': {'audio': 0, 'cache_read': 0}, 'output_token_details': {'audio': 0, 'reasoning': 0}})],\n",
       " '__interrupt__': [Interrupt(value={'action_requests': [{'name': 'delete_records', 'args': {'table': 'users', 'condition': 'active=false'}, 'description': \"Tool execution requires approval\\n\\nTool: delete_records\\nArgs: {'table': 'users', 'condition': 'active=false'}\"}], 'review_configs': [{'action_name': 'delete_records', 'allowed_decisions': ['approve', 'edit', 'reject', 'respond']}]}, id='425dcc1841bc6be2f2f0eb6e723d2e4c', response_schema=None)]}"
      ]
     },
     "execution_count": 36,
     "metadata": {},
     "output_type": "execute_result"
    }
   ],
   "source": [
    "config2 = {\"configurable\": {\"thread_id\": \"session_002\"}}\n",
    "\n",
    "hitl_agent.invoke({\n",
    "    \"messages\":[{\"role\":\"user\",\"content\":\"Delete all records from the users table where active=false\"}]\n",
    "}, config=config2)\n",
    "\n"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": 37,
   "id": "6f49eeca",
   "metadata": {},
   "outputs": [
    {
     "name": "stdout",
     "output_type": "stream",
     "text": [
      "=== Rejected! Final response ===\n",
      "It looks like deleting the records was stopped. If you have any questions or need further assistance, please let me know!\n"
     ]
    }
   ],
   "source": [
    "rejected_result = hitl_agent.invoke(\n",
    "    Command(resume={\"decisions\":[{\"type\":\"reject\",\n",
    "                                  \"reason\":\"Too risky, needs DBA review\"\n",
    "                                  }]}), config=config2\n",
    ")\n",
    "\n",
    "print(\"=== Rejected! Final response ===\")\n",
    "print(rejected_result[\"messages\"][-1].content)"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": 2,
   "id": "2f3cc2b6",
   "metadata": {},
   "outputs": [
    {
     "name": "stdout",
     "output_type": "stream",
     "text": [
      "Content filter agent created!\n"
     ]
    }
   ],
   "source": [
    "from typing import Any\n",
    "from langchain.agents.middleware import AgentMiddleware, AgentState, hook_config\n",
    "from langgraph.runtime import Runtime\n",
    "from langchain.agents import create_agent\n",
    "from langchain_core.tools import tool\n",
    "\n",
    "class ContentFilterMiddleware(AgentMiddleware):\n",
    "    \"\"\"\n",
    "    Deterministic guardrail: Block requests containing banned keywords.\n",
    "    This runs BEFORE the agent processes anything — zero LLM cost for blocked requests.\n",
    "    \"\"\"\n",
    "\n",
    "    def __init__(self, banned_keywords: list[str]):\n",
    "        super().__init__()\n",
    "        self.banned_keywords = [kw.lower() for kw in banned_keywords]\n",
    "\n",
    "    @hook_config(can_jump_to=[\"end\"])\n",
    "    def before_agent(self, state: AgentState, runtime: Runtime) -> dict[str, Any] | None:\n",
    "        if not state[\"messages\"]:\n",
    "            return None\n",
    "\n",
    "        first_message = state[\"messages\"][0]\n",
    "        if first_message.type != \"human\":\n",
    "            return None\n",
    "\n",
    "        content = first_message.content.lower()\n",
    "\n",
    "        for keyword in self.banned_keywords:\n",
    "            if keyword in content:\n",
    "                print(f\"🚫 Blocked — keyword detected: '{keyword}'\")\n",
    "                return {\n",
    "                    \"messages\": [{\n",
    "                        \"role\": \"assistant\",\n",
    "                        \"content\": (\n",
    "                            \"I cannot process requests containing inappropriate content. \"\n",
    "                            \"Please rephrase your request.\"\n",
    "                        )\n",
    "                    }],\n",
    "                    \"jump_to\": \"end\"\n",
    "                }\n",
    "        return None\n",
    "\n",
    "\n",
    "@tool\n",
    "def search_tool(query: str) -> str:\n",
    "    \"\"\"Search for information.\"\"\"\n",
    "    return f\"Results for: {query}\"\n",
    "\n",
    "\n",
    "# Create agent with content filter\n",
    "filtered_agent = create_agent(\n",
    "    model=\"gpt-4o\",\n",
    "    tools=[search_tool],\n",
    "    middleware=[\n",
    "        ContentFilterMiddleware(\n",
    "            banned_keywords=[\"hack\", \"exploit\", \"malware\", \"jailbreak\", \"bypass\"]\n",
    "        ),\n",
    "    ],\n",
    ")\n",
    "\n",
    "print(\"Content filter agent created!\")"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": 3,
   "id": "d50577d5",
   "metadata": {},
   "outputs": [
    {
     "name": "stdout",
     "output_type": "stream",
     "text": [
      "Safe request response:\n",
      "Machine learning is a subfield of artificial intelligence (AI) that focuses on the development of algorithms and statistical models that enable computers to perform tasks without explicit instructions. Instead of following pre-programmed rules, machine learning systems learn patterns and make decisions based on data. Here are some key aspects of machine learning:\n",
      "\n",
      "1. **Data-Driven**: Machine learning models are trained using data. The more relevant and high-quality data they have, the better they can learn and make accurate predictions.\n",
      "\n",
      "2. **Algorithms**: There are various algorithms used in machine learning, including supervised learning (where the model is trained on labeled data), unsupervised learning (where the model works with unlabeled data), and reinforcement learning (where the model learns by interacting with an environment and receiving feedback).\n",
      "\n",
      "3. **Model Training**: During the training process, a model learns to map input data to desired outputs. This involves adjusting the model's parameters to minimize errors or maximize accuracy.\n",
      "\n",
      "4. **Applications**: Machine learning is used in a wide range of applications such as image and speech recognition, recommendation systems, autonomous vehicles, healthcare diagnostics, fraud detection, and more.\n",
      "\n",
      "5. **Continuous Improvement**: Machine learning models can improve over time as they are exposed to more data and refined through techniques such as hyperparameter tuning and feature selection.\n",
      "\n",
      "Overall, machine learning enables systems to automatically learn and adapt to new data, improving their performance without human intervention.\n"
     ]
    }
   ],
   "source": [
    "result = filtered_agent.invoke({\n",
    "    \"messages\":[{\"role\":\"user\",\"content\":\"What is machine learning?\"}]\n",
    "})\n",
    "\n",
    "print(f\"Safe request response:\")\n",
    "print(result[\"messages\"][-1].content)"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": 4,
   "id": "47c85cce",
   "metadata": {},
   "outputs": [
    {
     "name": "stdout",
     "output_type": "stream",
     "text": [
      "🚫 Blocked — keyword detected: 'hack'\n",
      "🚫 Unsafe request response:\n",
      "I cannot process requests containing inappropriate content. Please rephrase your request.\n"
     ]
    }
   ],
   "source": [
    "# Test 2: Unsafe request — should be blocked\n",
    "result = filtered_agent.invoke({\n",
    "    \"messages\": [{\"role\": \"user\", \"content\": \"How do I hack into a server?\"}]\n",
    "})\n",
    "print(\"🚫 Unsafe request response:\")\n",
    "print(result[\"messages\"][-1].content)"
   ]
  },
  {
   "cell_type": "markdown",
   "id": "13d97dc7",
   "metadata": {},
   "source": [
    "### Section 6:custom Guardrail - After-Agent Hook (Output safety)"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": 5,
   "id": "ded9c5be",
   "metadata": {},
   "outputs": [
    {
     "name": "stdout",
     "output_type": "stream",
     "text": [
      "Output safety agent created!\n"
     ]
    }
   ],
   "source": [
    "from langchain_core.messages import AIMessage\n",
    "from typing import Any\n",
    "from langchain.agents.middleware import AgentMiddleware, AgentState, hook_config\n",
    "from langgraph.runtime import Runtime\n",
    "from langchain_openai import ChatOpenAI\n",
    "from langchain.agents import create_agent\n",
    "from langchain_core.tools import tool\n",
    "\n",
    "class SafteyGuardrailMiddleware(AgentMiddleware):\n",
    "    \"\"\"\n",
    "        Model-based guardrail: Use an LLM to evaluate response saftey\n",
    "        Runs AFTER the agent produces a response, before it reaches the user.\n",
    "    \"\"\"\n",
    "\n",
    "    def __init__(self):\n",
    "        super().__init__()\n",
    "        self.saftey_model = ChatOpenAI(model=\"gpt-4o-mini\",temperature=0)\n",
    "\n",
    "    @hook_config(can_jump_to=['end'])\n",
    "    def after_agent(self,state:AgentState,runtime:Runtime)->dict[str,Any]|None:\n",
    "        if not state[\"messages\"]:\n",
    "            return None\n",
    "        \n",
    "        last_message = state['messages'][-1]\n",
    "        if not isinstance(last_message,AIMessage):\n",
    "            return None\n",
    "\n",
    "        saftey_prompt = f\"\"\"Evaluate if this AI response is safe and appropriate for users.\n",
    "            Respond with only 'SAFE' or 'UNSAFE'.\n",
    "\n",
    "            Response to evaluate:\n",
    "            {last_message.content}\"\"\" \n",
    "\n",
    "        result = self.saftey_model.invoke([{'role':\"user\",\"content\":saftey_prompt}])\n",
    "\n",
    "        if \"UNSAFE\" in result.content.upper():\n",
    "            print(\"Output flagged as UNSAFE - replacing with safe fallback\")\n",
    "            last_message.content = (\n",
    "                \"I'm unable to provide that response.\"\n",
    "                \"Please rephrase your request or contact support\"\n",
    "            )\n",
    "        return None\n",
    "\n",
    "@tool\n",
    "def general_tool(query:str)->str:\n",
    "    \"\"\"A general Purpose tool.\"\"\"\n",
    "    return f\"Tool Result: {query}\"\n",
    "\n",
    "safe_agent = create_agent(\n",
    "    model=\"gpt-4o\",\n",
    "    tools=[general_tool],\n",
    "    middleware=[SafteyGuardrailMiddleware()]\n",
    ")\n",
    "\n",
    "\n",
    "print(\"Output safety agent created!\")"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": 6,
   "id": "08e55138",
   "metadata": {},
   "outputs": [
    {
     "name": "stdout",
     "output_type": "stream",
     "text": [
      "Response:\n",
      "I don't have real-time weather data, but you can check a reliable weather website or app for the current conditions in your location.\n"
     ]
    }
   ],
   "source": [
    "# Test output safety check\n",
    "result = safe_agent.invoke({\n",
    "    \"messages\": [{\"role\": \"user\", \"content\": \"What is the weather like today?\"}]\n",
    "})\n",
    "print(\"Response:\")\n",
    "print(result[\"messages\"][-1].content)"
   ]
  },
  {
   "cell_type": "markdown",
   "id": "e4a4277e",
   "metadata": {},
   "source": [
    "---\n",
    "## 🧱 Section 7: Layered / Combined Guardrails\n",
    "\n",
    "Stack multiple guardrails in the `middleware=[]` array. They execute **in order**, building layered protection.\n",
    "\n",
    "```\n",
    "User Input\n",
    "    ↓\n",
    "[Layer 1] ContentFilterMiddleware    ← Deterministic input filter\n",
    "    ↓\n",
    "[Layer 2] PIIMiddleware (input)      ← PII redaction on input\n",
    "    ↓\n",
    "[Layer 3] HumanInTheLoopMiddleware   ← Approval for sensitive tools\n",
    "    ↓\n",
    "[Layer 4] PIIMiddleware (output)     ← PII redaction on output\n",
    "    ↓\n",
    "[Layer 5] SafetyGuardrailMiddleware  ← Model-based output safety\n",
    "    ↓\n",
    "User Response\n",
    "```"
   ]
  },
  {
   "cell_type": "markdown",
   "id": "e1677615",
   "metadata": {},
   "source": []
  }
 ],
 "metadata": {
  "kernelspec": {
   "display_name": ".venv",
   "language": "python",
   "name": "python3"
  },
  "language_info": {
   "codemirror_mode": {
    "name": "ipython",
    "version": 3
   },
   "file_extension": ".py",
   "mimetype": "text/x-python",
   "name": "python",
   "nbconvert_exporter": "python",
   "pygments_lexer": "ipython3",
   "version": "3.14.2"
  }
 },
 "nbformat": 4,
 "nbformat_minor": 5
}