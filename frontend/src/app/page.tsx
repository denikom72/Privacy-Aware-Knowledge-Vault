import { useState, useEffect } from 'react';

interface Document {
  documentId: string;
  title: string;
  status: string;
  allowedRoles: string[];
  department: string;
  uploadedAt: string;
}

export default function Home() {
  const [file, setFile] = useState<File | null>(null);
  const [title, setTitle] = useState<string>('');
  const [documents, setDocuments] = useState<Document[]>([]);
  const [message, setMessage] = useState<string>('');

  const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000';

  useEffect(() => {
    fetchDocuments();
  }, []);

  const fetchDocuments = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/documents`);
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      const data: Document[] = await response.json();
      setDocuments(data);
    } catch (error: any) {
      setMessage(`Failed to fetch documents: ${error.message}`);
      console.error("Error fetching documents:", error);
    }
  };

  const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    if (event.target.files) {
      setFile(event.target.files[0]);
    }
  };

  const handleTitleChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    setTitle(event.target.value);
  };

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!file) {
      setMessage('Please select a file to upload.');
      return;
    }

    const formData = new FormData();
    formData.append('file', file);
    if (title) {
      formData.append('title', title);
    }

    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/documents`, {
        method: 'POST',
        body: formData,
      });

      if (response.status === 413) {
        setMessage('File too large. Max 50MB allowed.');
        return;
      }

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || `HTTP error! status: ${response.status}`);
      }

      const result = await response.json();
      setMessage(`Upload successful! Document ID: ${result.documentId}`);
      setFile(null);
      setTitle('');
      fetchDocuments(); // Refresh the list of documents
    } catch (error: any) {
      setMessage(`Upload failed: ${error.message}`);
      console.error("Error uploading document:", error);
    }
  };

  return (
    <div className="container mx-auto p-4">
      <h1 className="text-3xl font-bold mb-6">Privacy Aware Vault</h1>

      <div className="mb-8 p-6 border rounded-lg shadow-md bg-white">
        <h2 className="text-2xl font-semibold mb-4">Upload Document</h2>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label htmlFor="file" className="block text-sm font-medium text-gray-700">Select File:</label>
            <input
              type="file"
              id="file"
              onChange={handleFileChange}
              className="mt-1 block w-full text-sm text-gray-500
                file:mr-4 file:py-2 file:px-4
                file:rounded-full file:border-0
                file:text-sm file:font-semibold
                file:bg-blue-50 file:text-blue-700
                hover:file:bg-blue-100"
            />
          </div>
          <div>
            <label htmlFor="title" className="block text-sm font-medium text-gray-700">Title (Optional):</label>
            <input
              type="text"
              id="title"
              value={title}
              onChange={handleTitleChange}
              placeholder="Enter document title"
              className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
            />
          </div>
          <button
            type="submit"
            className="inline-flex justify-center py-2 px-4 border border-transparent shadow-sm text-sm font-medium rounded-md text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
            disabled={!file}
          >
            Upload
          </button>
        </form>
        {message && <p className="mt-4 text-sm text-gray-600">{message}</p>}
      </div>

      <div className="p-6 border rounded-lg shadow-md bg-white">
        <h2 className="text-2xl font-semibold mb-4">My Documents</h2>
        {documents.length === 0 ? (
          <p>No documents found.</p>
        ) : (
          <ul className="divide-y divide-gray-200">
            {documents.map((doc) => (
              <li key={doc.documentId} className="py-4">
                <p className="text-lg font-medium text-gray-900">{doc.title || 'Untitled Document'}</p>
                <p className="text-sm text-gray-500">ID: {doc.documentId}</p>
                <p className="text-sm text-gray-500">Status: {doc.status}</p>
                <p className="text-sm text-gray-500">Department: {doc.department}</p>
                <p className="text-sm text-gray-500">Roles: {doc.allowedRoles.join(', ')}</p>
                <p className="text-sm text-gray-500">Uploaded At: {new Date(doc.uploadedAt).toLocaleString()}</p>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}