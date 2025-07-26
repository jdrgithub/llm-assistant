import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Generator
from langchain.schema import Document

logger = logging.getLogger(__name__)


def parse_chatgpt_conversation(conversation: Dict[str, Any], 
                              source_file: str) -> List[Document]:
    """
    Parse a single ChatGPT conversation object into LangChain Documents.
    
    Args:
        conversation: A single conversation object from the ChatGPT export
        source_file: Path to the source file for metadata
    
    Returns:
        List of Document objects
    """
    docs = []
    
    try:
        title = conversation.get("title", "Untitled")
        mapping = conversation.get("mapping", {})
        
        # Track conversation structure
        conversation_text = []
        conversation_text.append(f"Conversation: {title}")
        conversation_text.append("=" * 50)
        
        # Process messages in order
        processed_messages = []
        
        # Find root message (usually starts with "client-created-root")
        root_id = None
        for msg_id, msg_data in mapping.items():
            if msg_data.get("parent") is None:
                root_id = msg_id
                break
        
        if root_id:
            # Traverse the conversation tree
            processed_messages = traverse_conversation_tree(mapping, root_id)
        
        # If no tree structure found, process all messages
        if not processed_messages:
            for msg_id, msg_data in mapping.items():
                message = msg_data.get("message", {})
                if message:
                    processed_messages.append((msg_id, message))
        
        # Create documents from messages
        for msg_id, message in processed_messages:
            author = message.get("author", {}).get("role", "unknown")
            content = message.get("content", {})
            
            if content.get("content_type") == "text":
                parts = content.get("parts", [])
                if parts:
                    text = "\n".join(parts)
                    if text.strip():
                        # Create individual message document
                        message_doc = Document(
                            page_content=text,
                            metadata={
                                "source": source_file,
                                "conversation_title": title,
                                "message_id": msg_id,
                                "author": author,
                                "message_type": "individual"
                            }
                        )
                        docs.append(message_doc)
                        
                        # Add to conversation text
                        conversation_text.append(f"\n{author.upper()}:")
                        conversation_text.append(text)
        
        # Create full conversation document
        if conversation_text:
            full_conversation = "\n".join(conversation_text)
            conversation_doc = Document(
                page_content=full_conversation,
                metadata={
                    "source": source_file,
                    "conversation_title": title,
                    "message_type": "full_conversation",
                    "message_count": len(processed_messages)
                }
            )
            docs.append(conversation_doc)
            
    except Exception as e:
        logger.error(f"Error parsing conversation: {e}")
    
    return docs


def traverse_conversation_tree(mapping: Dict[str, Any], node_id: str, 
                             visited: set = None) -> List[tuple]:
    """
    Traverse the conversation tree in order and return messages.
    
    Args:
        mapping: The mapping dictionary from the conversation
        node_id: Current node ID to process
        visited: Set of already visited nodes to prevent cycles
    
    Returns:
        List of (message_id, message) tuples in conversation order
    """
    if visited is None:
        visited = set()
    
    if node_id in visited:
        return []
    
    visited.add(node_id)
    messages = []
    
    node_data = mapping.get(node_id, {})
    message = node_data.get("message")
    
    if message:
        messages.append((node_id, message))
    
    # Process children in order
    children = node_data.get("children", [])
    for child_id in children:
        child_messages = traverse_conversation_tree(mapping, child_id, visited)
        messages.extend(child_messages)
    
    return messages


def load_chatgpt_file(filepath: str, batch_size: int = 100) -> Generator[List[Document], None, None]:
    """
    Load a ChatGPT export file and yield batches of documents.
    
    Args:
        filepath: Path to the ChatGPT export file
        batch_size: Number of conversations to process per batch
    
    Yields:
        Batches of Document objects
    """
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        if isinstance(data, list):
            # New format: list of conversation objects
            conversations = data
        elif isinstance(data, dict) and "conversations" in data:
            # Old format: dict with conversations key
            conversations = data["conversations"]
        else:
            raise ValueError("Unsupported ChatGPT export format")
        
        logger.info(f"Found {len(conversations)} conversations in {filepath}")
        
        # Process conversations in batches
        for i in range(0, len(conversations), batch_size):
            batch = conversations[i:i + batch_size]
            batch_docs = []
            
            for conv in batch:
                docs = parse_chatgpt_conversation(conv, filepath)
                batch_docs.extend(docs)
            
            logger.info(f"Processed batch {i//batch_size + 1}: {len(batch_docs)} documents")
            yield batch_docs
            
    except Exception as e:
        logger.error(f"Error loading ChatGPT file {filepath}: {e}")
        yield []


def get_conversation_stats(filepath: str) -> Dict[str, Any]:
    """
    Get statistics about a ChatGPT export file without processing all content.
    
    Args:
        filepath: Path to the ChatGPT export file
    
    Returns:
        Dictionary with statistics
    """
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        if isinstance(data, list):
            conversations = data
        elif isinstance(data, dict) and "conversations" in data:
            conversations = data["conversations"]
        else:
            return {"error": "Unsupported format"}
        
        total_messages = 0
        total_text_length = 0
        conversation_titles = []
        
        for conv in conversations:
            title = conv.get("title", "Untitled")
            conversation_titles.append(title)
            
            mapping = conv.get("mapping", {})
            for msg_id, msg_data in mapping.items():
                message = msg_data.get("message", {})
                content = message.get("content", {})
                
                if content.get("content_type") == "text":
                    parts = content.get("parts", [])
                    if parts:
                        total_messages += 1
                        total_text_length += sum(len(part) for part in parts)
        
        return {
            "total_conversations": len(conversations),
            "total_messages": total_messages,
            "total_text_length": total_text_length,
            "average_messages_per_conversation": total_messages / len(conversations) if conversations else 0,
            "conversation_titles": conversation_titles[:10]  # First 10 titles
        }
        
    except Exception as e:
        return {"error": str(e)} 