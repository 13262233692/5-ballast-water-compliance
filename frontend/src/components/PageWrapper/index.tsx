import React from 'react';
import { Spin } from 'antd';

interface PageWrapperProps {
  loading?: boolean;
  children: React.ReactNode;
}

const PageWrapper: React.FC<PageWrapperProps> = ({ loading, children }) => {
  return (
    <div style={{ position: 'relative', minHeight: 200 }}>
      <Spin spinning={loading} tip="加载中...">
        {children}
      </Spin>
    </div>
  );
};

export default PageWrapper;
