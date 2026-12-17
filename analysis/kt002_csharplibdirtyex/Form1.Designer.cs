namespace Shizuku_Lib_Example
{
    partial class TestForm
    {
        /// <summary>
        /// 必需的设计器变量。
        /// </summary>
        private System.ComponentModel.IContainer components = null;

        /// <summary>
        /// 清理所有正在使用的资源。
        /// </summary>
        /// <param name="disposing">如果应释放托管资源，为 true；否则为 false。</param>
        protected override void Dispose(bool disposing)
        {
            if (disposing && (components != null))
            {
                components.Dispose();
            }
            base.Dispose(disposing);
        }

        #region Windows 窗体设计器生成的代码

        /// <summary>
        /// 设计器支持所需的方法 - 不要修改
        /// 使用代码编辑器修改此方法的内容。
        /// </summary>
        private void InitializeComponent()
        {
            this.ConnectButton = new System.Windows.Forms.Button();
            this.LoadControlButton = new System.Windows.Forms.Button();
            this.SuspendLayout();
            // 
            // ConnectButton
            // 
            this.ConnectButton.FlatStyle = System.Windows.Forms.FlatStyle.Popup;
            this.ConnectButton.Location = new System.Drawing.Point(148, 41);
            this.ConnectButton.Name = "ConnectButton";
            this.ConnectButton.Size = new System.Drawing.Size(75, 23);
            this.ConnectButton.TabIndex = 0;
            this.ConnectButton.Text = "Connect";
            this.ConnectButton.UseVisualStyleBackColor = true;
            this.ConnectButton.Click += new System.EventHandler(this.ConnectButton_Click);
            // 
            // LoadControlButton
            // 
            this.LoadControlButton.Enabled = false;
            this.LoadControlButton.FlatStyle = System.Windows.Forms.FlatStyle.Popup;
            this.LoadControlButton.Location = new System.Drawing.Point(148, 79);
            this.LoadControlButton.Name = "LoadControlButton";
            this.LoadControlButton.Size = new System.Drawing.Size(102, 23);
            this.LoadControlButton.TabIndex = 1;
            this.LoadControlButton.Text = "Load ON/OFF";
            this.LoadControlButton.UseVisualStyleBackColor = true;
            this.LoadControlButton.Click += new System.EventHandler(this.LoadControlButton_Click);
            // 
            // TestForm
            // 
            this.AutoScaleDimensions = new System.Drawing.SizeF(6F, 12F);
            this.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
            this.ClientSize = new System.Drawing.Size(284, 261);
            this.Controls.Add(this.LoadControlButton);
            this.Controls.Add(this.ConnectButton);
            this.Name = "TestForm";
            this.Text = "Shizuku Lib Example";
            this.ResumeLayout(false);

        }

        #endregion

        private System.Windows.Forms.Button ConnectButton;
        private System.Windows.Forms.Button LoadControlButton;
    }
}

